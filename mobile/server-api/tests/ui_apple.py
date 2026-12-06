# Headless UI checks of app-0.5.0.js with a mocked Capacitor iOS / Android shell.
import json, time
from playwright.sync_api import sync_playwright

IOS_MOCK = r"""
(() => {
  window.__as = { buys: [], consumes: [], logins: 0 };
  const prices = { sits_300: "$2.99", sits_600: "$4.99", sits_1500: "$9.99" };
  window.Capacitor = {
    isNativePlatform: () => true, getPlatform: () => "ios",
    Plugins: {
      AppStoreBilling: {
        isReady: async () => ({ ready: true }),
        getProducts: async ({ ids }) => ({ products: ids.map((id) => ({ productId: id, title: id, price: prices[id], currency: "USD" })) }),
        purchase: async ({ productId, accountId }) => {
          window.__as.buys.push({ productId, accountId });
          const t = await window.signTx(productId, accountId, JSON.parse(localStorage.getItem("stishsits.acct")).id);
          return { status: "purchased", purchases: [{ productId, transactionId: t.id, purchaseToken: t.jws, state: "purchased", obfuscatedAccountId: accountId }] };
        },
        getUnfinished: async () => ({ purchases: [] }),
        consume: async (o) => { window.__as.consumes.push(o); return { consumed: true }; },
        addListener: () => ({ remove() {} }),
      },
      StishNativeInfo: { get: async () => ({ platform: "ios", googleIosClientId: "", appleSignIn: true, storeKit: true }) },
      SocialLogin: {
        initialize: async () => ({}),
        login: async ({ provider }) => { window.__as.logins++; if (provider !== "apple") throw new Error("no"); return { provider, result: { idToken: await window.appleIdToken(), accessToken: { token: "codeABCDEFGHIJ" }, profile: { givenName: "Rosie" } } }; },
        logout: async () => ({}),
      },
      Haptics: { impact: async () => {}, notification: async () => {} },
    },
  };
})();
"""
ANDROID_MOCK = r"""
(() => {
  window.Capacitor = { isNativePlatform: () => true, getPlatform: () => "android", Plugins: {
    PlayBilling: { getProducts: async ({ ids }) => ({ products: ids.map((id) => ({ productId: id, price: "$2.99" })) }), getUnfinished: async () => ({ purchases: [] }), addListener: () => ({}) },
    SocialLogin: { initialize: async () => ({}), login: async () => { throw new Error("x"); } } } };
})();
"""

def run(g):
    check, MOCK, tx, jws, acct_token = g["check"], g["MOCK"], g["tx"], g["jws"], g["acct_token"]
    import uuid as _uuid
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        n = {"i": 2000000}
        def sign_tx(product, account_uuid, acct):
            n["i"] += 1
            t = tx(n["i"], acct, product=product)
            t["appAccountToken"] = account_uuid
            MOCK["txs"][str(n["i"])] = t
            return {"id": str(n["i"]), "jws": jws(t)}
        page.expose_function("signTx", sign_tx)
        page.expose_function("appleIdToken", lambda: g["_idtok"]("001999.ui.0001"))
        page.add_init_script(IOS_MOCK)
        page.goto("http://127.0.0.1:8911/app/#me")
        page.wait_for_selector("#packs .pack", timeout=15000)
        packs = page.locator("#packs .pack").all_inner_texts()
        check("iOS: 3 packs from the App Store with App Store prices", len(packs) == 3 and "$2.99" in packs[0] and "$9.99" in packs[2], packs)
        note = page.locator("#shopNote").inner_text()
        check("iOS: shop note says App Store, no Stripe", "App Store" in note and "Stripe" not in note, note)
        check("iOS: Sign in with Apple button shown", page.locator("#appleNative").is_visible(), "")
        check("iOS: Google button hidden (no iOS client id in this build)", not page.locator("#googleNative").is_visible() and not page.locator("#googleBtnWrap").is_visible(), "")
        page.locator("#packs .pack").first.click()
        check("iOS: buy sheet says App Store", "App Store" in page.locator("#buyGo").inner_text() and "Apple" in page.locator("#buyPayLine").inner_text(), page.locator("#buyGo").inner_text())
        page.check("#buyAdult"); page.check("#buyAgree"); page.click("#buyGo")
        page.wait_for_function("document.querySelector('#thanksSub') && /SITS were added/.test(document.querySelector('#thanksSub').textContent)", timeout=15000)
        acct = page.evaluate("JSON.parse(localStorage.getItem('stishsits.acct')).id")
        st = page.evaluate("window.__as")
        check("iOS: purchase used the derived appAccountToken", st["buys"][0]["accountId"] == acct_token(acct), st)
        check("iOS: server credited 300 and app finished the transaction", "300 SITS were added" in page.locator("#thanksSub").inner_text() and len(st["consumes"]) == 1 and st["consumes"][0].get("transactionId"), (page.locator("#thanksSub").inner_text(), st))
        # Sign in with Apple
        page.goto("http://127.0.0.1:8911/app/?again=1#me"); page.wait_for_selector("#appleNative:not([hidden])", timeout=15000)
        page.click("#appleNative")
        page.wait_for_function("!document.querySelector('#signedInNote').hidden", timeout=15000)
        check("iOS: signed in with Apple, shows (Apple)", "(Apple)" in page.locator("#signedInAs").inner_text(), page.locator("#signedInAs").inner_text())
        page.goto("http://127.0.0.1:8911/app/?screen=rules"); page.wait_for_timeout(800)
        check("iOS: rules show 'Apple is not a sponsor'", page.locator("li.ios-only").is_visible(), "")
        check("iOS: no page errors", not errors, errors)
        # Android unchanged
        page2 = ctx.browser.new_context().new_page()
        errs2 = []; page2.on("pageerror", lambda e: errs2.append(str(e)))
        page2.add_init_script(ANDROID_MOCK)
        page2.goto("http://127.0.0.1:8911/app/#me"); page2.wait_for_selector("#packs .pack, #packs p", timeout=15000); page2.wait_for_timeout(800)
        check("Android: shop still says Google Play", "Google Play" in page2.locator("#shopNote").inner_text() or "Google Play" in page2.locator("#packs").inner_text(), page2.locator("#shopNote").inner_text())
        check("Android: no Apple button, no Apple rule", not page2.locator("#appleNative").is_visible() and not page2.locator("li.ios-only").is_visible(), "")
        check("Android: no page errors", not errs2, errs2)
        # Web unchanged
        page3 = ctx.browser.new_context().new_page(); errs3 = []; page3.on("pageerror", lambda e: errs3.append(str(e)))
        page3.goto("http://127.0.0.1:8911/app/#me"); page3.wait_for_timeout(1500)
        check("Web: no Apple button, shop is Stripe/web flow", not page3.locator("#appleNative").is_visible() and "App Store" not in page3.locator("#shopNote").inner_text(), page3.locator("#shopNote").inner_text())
        check("Web: no page errors", not errs3, errs3)
        page.goto("http://127.0.0.1:8911/app/?shot=1#me"); page.wait_for_timeout(1500)
        page.screenshot(path=g["T"] + "/ui-ios-me.png", full_page=False)
        b.close()
