# Continue with Google: StishSits Android

UPDATE Nov 22, 2026 11:30 PM CT: done in 1.1.0 (versionCode 4). @capgo/capacitor-social-login 8.7.13 installed, SocialLogin
config added, live app-0.4.7.js shows the native button. Remaining: step 6 (Play App Signing SHA-1 client) after first upload.


Status (Nov 22, 2026, 1:35 AM CT): web Google sign-in is LIVE on stishsits.com. Android is not built yet: do these steps in the
next APK/AAB after the merge executor's 0.1.3 build. Until then the app simply hides the Google button and shows email codes.

## IDs (public, not secrets). Google Cloud project `stishsits` (owner eric@armook.com, consent screen In production)
- Web client (this is the serverClientId / webClientId): `588393998915-hn8v8uj6g5nae9o7gesatsnccm4sg1l5.apps.googleusercontent.com`
- Android client, upload key (SHA-1 1C:9E…BF:E2): `588393998915-c5h1m8kub7hasi7isvvar388ud35f5q9.apps.googleusercontent.com`
- Android client, debug key (SHA-1 4D:70…6A): `588393998915-thsb42l8phm9i5n574603osis7b4phks.apps.googleusercontent.com`
- Android client, Play App Signing key: NOT YET. Create it once the app exists in Play Console (see step 6).
- Package name for every Android client: `com.armook.stishsits`

The Android client IDs are never put in the app or the server. Google matches them by package + signing SHA-1. The app only uses the Web client ID,
and the ID token it gets back has `aud` = the Web client ID, which is exactly what the server checks (STISH_GOOGLE_WEB_CLIENT_ID).

## Steps (in /workspace/stishsits-app)
1. `npm install @capgo/capacitor-social-login@^8.7.11` (same plugin + version as RockSong; uses Android Credential Manager, one-tap sheet).
2. capacitor.config.json, inside "plugins", add (Google only, others compiled out):
   ```json
   "SocialLogin": { "providers": { "google": true, "facebook": false, "apple": false, "twitter": false }, "logLevel": 1 }
   ```
3. Make sure `www/` has the 0.2.0 front end (index.html -> /app/js/app-0.2.0.js style paths as the merge set them). No JS change is needed:
   app-0.2.0.js already shows a native "Continue with Google" button when `Capacitor.Plugins.SocialLogin` exists and `/api/auth/config`
   returns a google id, and calls:
   `SocialLogin.initialize({ google: { webClientId: <id from /api/auth/config> } })` then
   `SocialLogin.login({ provider: "google", options: { scopes: ["email","profile"] } })` and posts `result.idToken` to `POST /api/auth/google`.
   (webClientId comes from the server config, so nothing is hard-coded; it equals the Web client ID above.)
   The app's API calls must go to https://stishsits.com (absolute base), as they already do for the bundled build.
4. `npx cap sync android`. No MainActivity change is needed for Google-only (RockSong runs the same way).
5. Bump versionCode/versionName, build: debug APK (debug key -> debug client) and release AAB signed with the StishSits upload key in
   /home/box/secure/stishsits-android/ (upload client). Never use RockSong's keystore.
6. After the first upload to Play Console: Test and release > App integrity > App signing > copy "App signing key certificate" SHA-1.
   In Google Cloud project `stishsits` > Google Auth Platform > Clients > Create client > Android, package `com.armook.stishsits`, that SHA-1.
   Installs from the Play testing link are signed with that key, so without this client Play testers get error 28444 (developer console not set up).
   No rebuild needed after adding it (can take minutes to a few hours to propagate).

## Test
- Sideload the debug APK on a phone with a Google account: You tab > Your player account > Continue with Google > one-tap sheet > signed in,
  SITS kept. Server logs a google sign-in; `/api/me` shows signInVia "google".
- Logcat tag `GoogleProvider` shows package + SHA-1 the device sees. Error 28444 = SHA-1/package/client mismatch. Error "16"/canceled = user closed it.
- iPhone: no Google/Apple native sign-in planned; email codes cover it (Eric, Nov 22).

## Rollback
- Server: remove `STISH_GOOGLE_WEB_CLIENT_ID` from ~/private_html/stishsits-stripe.env (button disappears everywhere, email codes stay).
- App: shipping without the plugin just hides the native button.
