# StishSits Google Play Billing (Android app 1.1.0, versionCode 4)

Built Nov 22, 2026 (America/Chicago). The web keeps Stripe; this is Android only.

## How it works
- App: local Capacitor plugin `PlayBilling` (android/app/src/main/java/com/armook/stishsits/PlayBillingPlugin.java,
  registered in MainActivity), Play Billing Library 8.3.0. Methods: isReady, getProducts, purchase, getUnfinished, consume;
  event purchasesUpdated. Each purchase sends obfuscatedAccountId = sha256("stishsits-play|"+accountId).
- Front end: app/js/app-0.4.7.js (live). In the Android app the You tab loads /api/play/packs + Play prices, shows the plain
  rules sheet (18+, non-refundable, paid through Google Play), opens Google Play, then POSTs the token to /api/play/verify.
  On every launch / return to the app it finishes any paid-but-unfinished purchase (getUnfinished -> verify).
- Server: app/api/play.php (required from app/api/index.php, route call playRoutes after salesRoutes). sales.php untouched.
  - GET /api/play/packs -> {enabled, packs[sits_300/600/1500], accountTag}
  - POST /api/play/verify {productId, purchaseToken} (X-Stish-Auth) -> Google Play Developer API
    purchases.products.get, checks purchaseState=0, account tag, product, then credits once (marker gp:<sha256(token)> in the
    account under the account lock + play-purchases/<hash>.json record + play-purchases.jsonl), then purchases.products.consume.
    Pending -> 202. Canceled -> 409. Other account -> 403/409. Repeat -> same answer, no extra SITS, consume retried.
- Packs (server table playPacks()): sits_300 = 300 SITS ($2.99), sits_600 = 600 ($4.99), sits_1500 = 1,500 ($9.99).
  Prices shown in the app come from Play Console, so set them there.
- Config in ~/private_html/stishsits-stripe.env (optional keys):
  STISH_PLAY_SA_FILE (default ~/private_html/stishsits-play.json), STISH_PLAY_SALES=off (pause),
  STISH_PLAY_ALLOW_TEST=off (stop crediting license-tester test purchases; default on for internal testing).
  STISH_PLAY_API_BASE is for local mock tests only.
- Until the service-account JSON exists, /api/play/packs says enabled:false and the app shows "SITS packs are paused right now."
  A purchase made while paused stays unconsumed and is added on the next app open once enabled (Google refunds anything not
  consumed within 3 days).

## Tests
- server-php/play/run_tests.py: 25/25 against a mock Google OAuth + Android Publisher API (signed JWT checked), incl. 6
  parallel verifies of one token credited once. ui_test.py: 19/19 headless UI with a mocked native plugin. live_check.py: 8/8.

## Eric: Play Console + Google Cloud setup (once)
1. Play Console > Settings > Payments profile: make sure ARMOOK LLC's merchant/payments profile is linked (needed to sell).
2. Upload store/StishSits-1.1.0.aab to Internal testing (this AAB has the BILLING permission, which unlocks product setup).
3. Monetize with Play > Products > One-time products > Create, then Activate each:
   sits_300 "300 SITS" US$2.99 · sits_600 "600 SITS" US$4.99 · sits_1500 "1,500 SITS" US$9.99 (IDs must match exactly).
4. Google Cloud project `stishsits` (NOT rocksong-play): APIs & Services > enable "Google Play Android Developer API".
   IAM & Admin > Service accounts > Create "stishsits-play-verify" (no project roles needed) > Keys > Add key > JSON.
5. Play Console > Users and permissions > Invite new users > the service account email > App permissions: StishSits >
   "View financial data, orders and cancellation survey responses" + "Manage orders and subscriptions" > Invite.
6. Give the JSON key file to the bot. It goes to ~/private_html/stishsits-play.json (chmod 600), never into git or the web root.
   Permission changes can take up to ~24-36 h to start working at Google.
7. Settings > License testing: add the testers' Gmail addresses (their purchases are free test purchases).
8. After the first upload: App integrity > App signing > copy the App signing key SHA-1 > Google Cloud `stishsits` >
   Google Auth Platform > Clients > Create Android client, package com.armook.stishsits, that SHA-1 (Play testers' Google sign-in).
9. Store listing / App content: "Contains in-app purchases" = Yes; Data safety: add Financial info > Purchase history
   (collected, not shared, for app functionality).

## Rollback
- Front end: cd ~/public_html && tar xzf ~/private_html/bak-pre-playbilling-20261122-231258.tgz && wp breeze purge --cache=all
  (index.html back to app-0.4.6.js, index.php without play.php, old terms.html). Then rm app/api/play.php app/js/app-0.4.7.js.
- Legal text: tar xzf ~/private_html/bak-pre-playbilling-legal-20261122-231258.tgz (from ~/public_html).
- Pause only Android packs without a deploy: add STISH_PLAY_SALES=off to ~/private_html/stishsits-stripe.env.
- Not built yet: refunds/voided purchases (Voided Purchases API or Real-time developer notifications). A refunded pack's SITS stay.
