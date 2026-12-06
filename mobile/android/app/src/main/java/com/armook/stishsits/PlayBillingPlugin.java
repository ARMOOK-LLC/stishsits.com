package com.armook.stishsits;

import android.app.Activity;

import com.android.billingclient.api.BillingClient;
import com.android.billingclient.api.BillingClientStateListener;
import com.android.billingclient.api.BillingFlowParams;
import com.android.billingclient.api.BillingResult;
import com.android.billingclient.api.ConsumeParams;
import com.android.billingclient.api.PendingPurchasesParams;
import com.android.billingclient.api.ProductDetails;
import com.android.billingclient.api.Purchase;
import com.android.billingclient.api.PurchasesUpdatedListener;
import com.android.billingclient.api.QueryProductDetailsParams;
import com.android.billingclient.api.QueryPurchasesParams;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;


import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Google Play Billing for StishSits SITS packs (one-time consumable products).
 * The app never credits SITS itself: every purchase token goes to
 * POST https://stishsits.com/app/api/play/verify, which checks it with the Google Play
 * Developer API, credits SITS once and consumes it. consume() here is a backup.
 */
@CapacitorPlugin(name = "PlayBilling")
public class PlayBillingPlugin extends Plugin implements PurchasesUpdatedListener {
    private BillingClient client;
    private final List<Runnable> waiting = new ArrayList<>();
    private boolean connecting = false;
    private PluginCall purchaseCall = null;
    private final Map<String, ProductDetails> details = new HashMap<>();

    @Override
    public void load() {
        client = BillingClient.newBuilder(getContext())
                .setListener(this)
                .enablePendingPurchases(PendingPurchasesParams.newBuilder().enableOneTimeProducts().build())
                .enableAutoServiceReconnection()
                .build();
    }

    private interface OnReady { void run(BillingResult r); }

    private void whenReady(OnReady fn) {
        if (client.isReady()) { fn.run(BillingResult.newBuilder().setResponseCode(BillingClient.BillingResponseCode.OK).build()); return; }
        synchronized (waiting) {
            waiting.add(() -> fn.run(lastSetup));
            if (connecting) return;
            connecting = true;
        }
        client.startConnection(new BillingClientStateListener() {
            @Override public void onBillingSetupFinished(BillingResult r) { lastSetup = r; flush(); }
            @Override public void onBillingServiceDisconnected() {
                lastSetup = BillingResult.newBuilder().setResponseCode(BillingClient.BillingResponseCode.SERVICE_DISCONNECTED)
                        .setDebugMessage("disconnected").build();
                flush();
            }
        });
    }
    private volatile BillingResult lastSetup = null;
    private void flush() {
        List<Runnable> run;
        synchronized (waiting) { run = new ArrayList<>(waiting); waiting.clear(); connecting = false; }
        for (Runnable r : run) r.run();
    }

    private static boolean ok(BillingResult r) { return r != null && r.getResponseCode() == BillingClient.BillingResponseCode.OK; }
    private static String why(BillingResult r) { return r == null ? "no result" : ("code " + r.getResponseCode() + (r.getDebugMessage() == null ? "" : ": " + r.getDebugMessage())); }

    @PluginMethod
    public void isReady(PluginCall call) {
        whenReady(r -> {
            JSObject o = new JSObject();
            o.put("ready", ok(r));
            o.put("code", r == null ? -1 : r.getResponseCode());
            o.put("message", r == null ? "" : r.getDebugMessage());
            call.resolve(o);
        });
    }

    @PluginMethod
    public void getProducts(PluginCall call) {
        JSArray ids = call.getArray("ids");
        List<QueryProductDetailsParams.Product> list = new ArrayList<>();
        try {
            for (Object id : ids.toList()) {
                list.add(QueryProductDetailsParams.Product.newBuilder().setProductId(String.valueOf(id))
                        .setProductType(BillingClient.ProductType.INAPP).build());
            }
        } catch (Exception e) { call.reject("ids must be a list of product ids"); return; }
        if (list.isEmpty()) { call.reject("no product ids"); return; }
        whenReady(r -> {
            if (!ok(r)) { call.reject("Google Play billing isn't available on this device (" + why(r) + ")", String.valueOf(r == null ? -1 : r.getResponseCode())); return; }
            client.queryProductDetailsAsync(QueryProductDetailsParams.newBuilder().setProductList(list).build(), (res, result) -> {
                if (!ok(res)) { call.reject("Couldn't load SITS packs from Google Play (" + why(res) + ")", String.valueOf(res.getResponseCode())); return; }
                JSArray out = new JSArray();
                for (ProductDetails d : result.getProductDetailsList()) {
                    details.put(d.getProductId(), d);
                    ProductDetails.OneTimePurchaseOfferDetails o = d.getOneTimePurchaseOfferDetails();
                    JSObject p = new JSObject();
                    p.put("productId", d.getProductId());
                    p.put("title", d.getTitle());
                    p.put("name", d.getName());
                    p.put("description", d.getDescription());
                    if (o != null) {
                        p.put("price", o.getFormattedPrice());
                        p.put("priceMicros", o.getPriceAmountMicros());
                        p.put("currency", o.getPriceCurrencyCode());
                    }
                    out.put(p);
                }
                JSObject ret = new JSObject();
                ret.put("products", out);
                call.resolve(ret);
            });
        });
    }

    @PluginMethod
    public void purchase(PluginCall call) {
        String productId = call.getString("productId", "");
        String account = call.getString("accountId", "");
        ProductDetails d = details.get(productId);
        if (d == null) { call.reject("Load the packs first (unknown product " + productId + ")"); return; }
        if (purchaseCall != null) { call.reject("A purchase is already open."); return; }
        Activity act = getActivity();
        whenReady(r -> {
            if (!ok(r)) { call.reject("Google Play billing isn't available (" + why(r) + ")"); return; }
            List<BillingFlowParams.ProductDetailsParams> pd = new ArrayList<>();
            pd.add(BillingFlowParams.ProductDetailsParams.newBuilder().setProductDetails(d).build());
            BillingFlowParams.Builder b = BillingFlowParams.newBuilder().setProductDetailsParamsList(pd);
            if (account != null && !account.isEmpty()) b.setObfuscatedAccountId(account);
            call.setKeepAlive(true);
            purchaseCall = call;
            act.runOnUiThread(() -> {
                BillingResult res = client.launchBillingFlow(act, b.build());
                if (!ok(res)) {
                    PluginCall c = purchaseCall; purchaseCall = null;
                    if (c != null) {
                        c.setKeepAlive(false);
                        if (res.getResponseCode() == BillingClient.BillingResponseCode.ITEM_ALREADY_OWNED) {
                            JSObject o = new JSObject(); o.put("status", "already_owned"); o.put("purchases", new JSArray()); c.resolve(o);
                        } else c.reject("Google Play couldn't open the purchase (" + why(res) + ")", String.valueOf(res.getResponseCode()));
                    }
                }
            });
        });
    }

    @Override
    public void onPurchasesUpdated(BillingResult res, List<Purchase> purchases) {
        JSObject o = new JSObject();
        JSArray arr = new JSArray();
        if (purchases != null) for (Purchase p : purchases) arr.put(toJs(p));
        String status;
        int code = res.getResponseCode();
        if (code == BillingClient.BillingResponseCode.OK) {
            boolean anyPending = false;
            if (purchases != null) for (Purchase p : purchases) if (p.getPurchaseState() == Purchase.PurchaseState.PENDING) anyPending = true;
            status = anyPending ? "pending" : "purchased";
        } else if (code == BillingClient.BillingResponseCode.USER_CANCELED) status = "canceled";
        else if (code == BillingClient.BillingResponseCode.ITEM_ALREADY_OWNED) status = "already_owned";
        else status = "error";
        o.put("status", status);
        o.put("code", code);
        o.put("message", res.getDebugMessage());
        o.put("purchases", arr);
        PluginCall c = purchaseCall; purchaseCall = null;
        if (c != null) { c.setKeepAlive(false); c.resolve(o); }
        else notifyListeners("purchasesUpdated", o, true);
    }

    @PluginMethod
    public void getUnfinished(PluginCall call) {
        whenReady(r -> {
            if (!ok(r)) { call.reject("Google Play billing isn't available (" + why(r) + ")"); return; }
            client.queryPurchasesAsync(QueryPurchasesParams.newBuilder().setProductType(BillingClient.ProductType.INAPP).build(), (res, list) -> {
                if (!ok(res)) { call.reject("Couldn't check purchases (" + why(res) + ")"); return; }
                JSArray arr = new JSArray();
                for (Purchase p : list) arr.put(toJs(p));
                JSObject o = new JSObject(); o.put("purchases", arr); call.resolve(o);
            });
        });
    }

    @PluginMethod
    public void consume(PluginCall call) {
        String token = call.getString("purchaseToken", "");
        if (token == null || token.isEmpty()) { call.reject("purchaseToken required"); return; }
        whenReady(r -> {
            if (!ok(r)) { call.reject("Google Play billing isn't available (" + why(r) + ")"); return; }
            client.consumeAsync(ConsumeParams.newBuilder().setPurchaseToken(token).build(), (res, t) -> {
                JSObject o = new JSObject();
                o.put("consumed", ok(res));
                o.put("code", res.getResponseCode());
                o.put("message", res.getDebugMessage());
                call.resolve(o);
            });
        });
    }

    private static JSObject toJs(Purchase p) {
        JSObject o = new JSObject();
        JSArray ids = new JSArray();
        for (String s : p.getProducts()) ids.put(s);
        o.put("productIds", ids);
        o.put("productId", p.getProducts().isEmpty() ? "" : p.getProducts().get(0));
        o.put("purchaseToken", p.getPurchaseToken());
        o.put("orderId", p.getOrderId() == null ? "" : p.getOrderId());
        o.put("state", p.getPurchaseState() == Purchase.PurchaseState.PURCHASED ? "purchased"
                : (p.getPurchaseState() == Purchase.PurchaseState.PENDING ? "pending" : "unspecified"));
        o.put("quantity", p.getQuantity());
        o.put("acknowledged", p.isAcknowledged());
        o.put("purchaseTime", p.getPurchaseTime());
        if (p.getAccountIdentifiers() != null) o.put("obfuscatedAccountId", p.getAccountIdentifiers().getObfuscatedAccountId());
        return o;
    }
}
