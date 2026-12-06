# StishSits iPhone app: how it fits together

- **App:** Capacitor 8 with Swift Package Manager (no CocoaPods). The iOS project is `ios/App/App.xcodeproj`.
  - Bundle ID `com.armook.stishsits`, team `FBHGHV44R4`, iPhone only, portrait.
  - Version 1.1.0.
- **Native code:** `ios/App/App/StishPlugins.swift`
  - `AppStoreBilling`: the StoreKit 2 consumables `sits_300`, `sits_600` and `sits_1500`, with the same JS API as the Android `PlayBilling` plugin.
    - The purchase carries an `appAccountToken` derived from the player account.
    - The JWS goes to the server, and the transaction is finished only after the server credits it.
    - Unfinished and updated transactions are retried at launch.
  - `StishNativeInfo` tells JS whether a Google iOS client ID is built in.
  - Both are registered by `StishBridgeViewController`, which is set in `Main.storyboard`.
- **Sign in with Apple** uses `@capgo/capacitor-social-login`, with the entitlement in `App/App.entitlements`.
- **Web code:** the app loads the live `https://stishsits.com/app/` (`server.url`); `www/` is only the offline fallback. The live page uses `app/js/app-0.5.2.js`. `IS_IOS` swaps Google Play names for App Store ones, hides Stripe, and shows the Apple button.
  - Next front-end build: start from **app-0.5.2.js** (Android work too), or the iOS changes are lost.
- **Server:** `server-api/apple.php` and `server-api/blocks.php`, live as `~/public_html/app/api/`.
  - `GET /api/auth/config`
  - `POST /api/auth/apple`
  - `GET /api/apple/packs`
  - `POST /api/apple/verify`: App Store Server API Get Transaction Info plus JWS chain check to the pinned Apple Root CA G3; credits idempotently per transaction ID.
  - `POST /api/apple/notify`: Server Notifications v2 for REFUND, REFUND_REVERSED and REVOKE.
  - `POST /api/blocks`, `POST /api/blocks/clear`, and the filtered `GET /api/wall`.
  - With no key, packs report `enabled:false` and verify returns 503 retry. It stays inert until `~/private_html/stishsits-apple.env` is set (see APPLE-RUNBOOK step 13).
- **Tests:** `server-api/tests/run_apple_tests.py` runs 56 server tests against a fake Apple PKI and a mock API. `UI=1` adds 15 Playwright tests. It expects the work tree described at the top of the file.
- **Cloud build:** `.github/workflows/ios-testflight.yml` runs on macos-26.
  - A push only compile-checks, unsigned.
  - **Run workflow** archives, exports the IPA as an artifact, and uploads it to TestFlight.

## GitHub Actions secrets (repo Settings → Secrets and variables → Actions)

| Name | Kind | What |
|---|---|---|
| `ASC_KEY_ID` | secret | App Store Connect API key ID |
| `ASC_ISSUER_ID` | secret | Issuer ID |
| `ASC_KEY_P8` | secret | base64 of the API key .p8 |
| `IOS_DIST_P12` | secret, optional | base64 Apple Distribution .p12 (manual signing) |
| `IOS_DIST_P12_PASSWORD` | secret, optional | its password |
| `IOS_PROFILE` | secret, optional | base64 `StishSits App Store` .mobileprovision |
| `GOOGLE_IOS_CLIENT_ID` | variable, optional | iOS OAuth client ID for Google sign-in |

With no p12 and profile, the build uses automatic signing through the API key, which needs the Admin role.

## Server rollback

```
cd ~/public_html && tar xzf ~/private_html/bak-pre-blocks-20261205-205826.tgz && rm app/api/blocks.php && wp breeze purge --cache=all   # undo Block only
cd ~/public_html && tar xzf ~/private_html/bak-pre-ios-20261205-204945.tgz && rm -f app/api/apple.php app/api/blocks.php && wp breeze purge --cache=all   # undo all iOS server work
```
