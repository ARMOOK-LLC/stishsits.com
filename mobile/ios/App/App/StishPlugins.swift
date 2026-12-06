import Foundation
import UIKit
import Capacitor
import StoreKit

// StishSits native plugins for iOS, registered by StishBridgeViewController.
//
// AppStoreBilling mirrors the Android PlayBilling plugin so the web app can use one flow:
//   isReady, getProducts({ids}), purchase({productId, accountId}), getUnfinished(), consume({purchaseToken | transactionId})
//   event "purchasesUpdated" ({purchases})
// Every purchase is a StoreKit 2 consumable. purchaseToken is the signed JWS transaction from Apple; the
// server (stishsits.com /api/apple/verify) checks Apple's signature, credits SITS once, and only then does
// the app call consume() to finish the transaction.
//
// StishNativeInfo tells the web app which optional native features this build has (Google sign-in on iOS
// needs a GIDClientID baked into Info.plist at build time).

@objc(AppStoreBillingPlugin)
public class AppStoreBillingPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "AppStoreBillingPlugin"
    public let jsName = "AppStoreBilling"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "isReady", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "getProducts", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "purchase", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "getUnfinished", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "consume", returnType: CAPPluginReturnPromise)
    ]

    private var products: [String: Product] = [:]
    // Transactions we handed to JS and that are waiting for the server to credit them.
    private var waiting: [UInt64: Transaction] = [:]
    private var waitingByToken: [String: UInt64] = [:]
    private let lock = NSLock()
    private var updatesTask: Task<Void, Never>?

    private func locked<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }

    override public func load() {
        // Purchases that finish outside purchase() (Ask to Buy approved, interrupted purchase, purchase on another device).
        updatesTask = Task.detached(priority: .background) { [weak self] in
            for await result in Transaction.updates {
                guard let self = self else { return }
                let dict = self.remember(result)
                self.notifyListeners("purchasesUpdated", data: ["purchases": [dict]])
            }
        }
    }

    deinit { updatesTask?.cancel() }

    private func remember(_ result: VerificationResult<Transaction>) -> [String: Any] {
        let tx = result.unsafePayloadValue
        let jws = result.jwsRepresentation
        locked {
            waiting[tx.id] = tx
            waitingByToken[jws] = tx.id
        }
        var d: [String: Any] = [
            "productId": tx.productID,
            "transactionId": String(tx.id),
            "originalTransactionId": String(tx.originalID),
            "purchaseToken": jws,
            "quantity": tx.purchasedQuantity,
            "purchaseTime": Int(tx.purchaseDate.timeIntervalSince1970 * 1000),
            "state": tx.revocationDate == nil ? "purchased" : "revoked"
        ]
        if case .unverified(_, let err) = result { d["localCheck"] = "unverified: \(err.localizedDescription)" }
        if let token = tx.appAccountToken { d["obfuscatedAccountId"] = token.uuidString.lowercased() }
        return d
    }

    private func loadProducts(_ ids: [String]) async throws -> [Product] {
        let list = try await Product.products(for: ids)
        locked { for p in list { products[p.id] = p } }
        return list
    }

    @objc func isReady(_ call: CAPPluginCall) {
        call.resolve(["ready": AppStore.canMakePayments])
    }

    @objc func getProducts(_ call: CAPPluginCall) {
        let ids = (call.getArray("ids", String.self) ?? []).filter { !$0.isEmpty }
        if ids.isEmpty { call.reject("ids is required"); return }
        Task {
            do {
                let list = try await self.loadProducts(ids)
                let out: [[String: Any]] = list.map { p in
                    [
                        "productId": p.id,
                        "title": p.displayName,
                        "description": p.description,
                        "price": p.displayPrice,
                        "priceAmount": NSDecimalNumber(decimal: p.price).doubleValue,
                        "currency": p.priceFormatStyle.currencyCode
                    ]
                }
                call.resolve(["products": out])
            } catch {
                call.reject("Couldn't load products from the App Store: \(error.localizedDescription)")
            }
        }
    }

    @objc func purchase(_ call: CAPPluginCall) {
        guard let productId = call.getString("productId"), !productId.isEmpty else { call.reject("productId is required"); return }
        let accountId = call.getString("accountId") ?? ""
        Task {
            do {
                var product = self.locked { self.products[productId] }
                if product == nil { product = try await self.loadProducts([productId]).first }
                guard let product = product else {
                    call.resolve(["status": "error", "message": "That SITS pack isn't available in the App Store right now."])
                    return
                }
                var options: Set<Product.PurchaseOption> = []
                if let token = UUID(uuidString: accountId) { options.insert(.appAccountToken(token)) }
                let result = try await product.purchase(options: options)
                switch result {
                case .success(let verification):
                    let d = self.remember(verification)
                    call.resolve(["status": "purchased", "purchases": [d]])
                case .userCancelled:
                    call.resolve(["status": "canceled"])
                case .pending:
                    call.resolve(["status": "pending"])
                @unknown default:
                    call.resolve(["status": "error", "message": "The App Store couldn't finish the purchase."])
                }
            } catch {
                call.resolve(["status": "error", "message": error.localizedDescription])
            }
        }
    }

    @objc func getUnfinished(_ call: CAPPluginCall) {
        Task {
            var out: [[String: Any]] = []
            for await result in Transaction.unfinished {
                out.append(self.remember(result))
            }
            call.resolve(["purchases": out])
        }
    }

    @objc func consume(_ call: CAPPluginCall) {
        let token = call.getString("purchaseToken") ?? ""
        let idText = call.getString("transactionId") ?? ""
        Task {
            let (txId, known): (UInt64?, Transaction?) = self.locked {
                var id = UInt64(idText)
                if id == nil, !token.isEmpty { id = self.waitingByToken[token] }
                return (id, id.flatMap { self.waiting[$0] })
            }
            var tx = known
            if tx == nil, let wanted = txId {
                for await result in Transaction.unfinished where result.unsafePayloadValue.id == wanted {
                    tx = result.unsafePayloadValue
                    break
                }
            }
            guard let found = tx else { call.resolve(["consumed": false]); return }
            await found.finish()
            self.locked {
                self.waiting.removeValue(forKey: found.id)
                if !token.isEmpty { self.waitingByToken.removeValue(forKey: token) }
            }
            call.resolve(["consumed": true])
        }
    }
}

@objc(StishNativeInfoPlugin)
public class StishNativeInfoPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "StishNativeInfoPlugin"
    public let jsName = "StishNativeInfo"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "get", returnType: CAPPluginReturnPromise)
    ]

    @objc func get(_ call: CAPPluginCall) {
        let info = Bundle.main.infoDictionary ?? [:]
        let gid = (info["GIDClientID"] as? String) ?? ""
        let schemes = ((info["CFBundleURLTypes"] as? [[String: Any]]) ?? []).flatMap { ($0["CFBundleURLSchemes"] as? [String]) ?? [] }
        // Google sign-in is only safe when the reversed client id URL scheme is registered too.
        let googleReady = !gid.isEmpty && schemes.contains { $0.split(separator: ".").reversed().joined(separator: ".") == gid }
        call.resolve([
            "platform": "ios",
            "version": (info["CFBundleShortVersionString"] as? String) ?? "",
            "build": (info["CFBundleVersion"] as? String) ?? "",
            "googleIosClientId": googleReady ? gid : "",
            "appleSignIn": true,
            "storeKit": true
        ])
    }
}

class StishBridgeViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(AppStoreBillingPlugin())
        bridge?.registerPluginInstance(StishNativeInfoPlugin())
    }
}
