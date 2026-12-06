# StishSits app (MVP)

Sit still. Share the funny moment. SITS are in-game points only — not money, not crypto, no wallets.

This is a **local preview**. It is not on stishsits.com and not on Google Play yet. ARMOOK LLC.

## What’s in this preview

- A Sit: hold still on camera, say a tongue-twister when asked, get a time score
- Auto 5-second clips (start, end, and the funny moment)
- Scroller Wall with likes, comments, share, report, and owner-delete
- 18+ and plain-English rules, shown the first time you tap Sit (not on arrival)
- Free starter SITS (50) and 3 free daily challenge tickets (America/Chicago)
- SITS packs: Stripe on the web, Google Play Billing in the Android app (docs/PLAY-BILLING.md), StoreKit in the iPhone app (docs/IOS.md). No ads.
- iPhone: Capacitor iOS project in `ios/`, cloud build to TestFlight via `.github/workflows/ios-testflight.yml`, Apple steps in `docs/APPLE-RUNBOOK.md`, store copy in `store/app-store/LISTING.md`.

## How to run it locally

```bash
cd /workspace/stishsits-app
npm install
npm start
```

Then open [http://127.0.0.1:8787](http://127.0.0.1:8787). Allow the camera to play a real Sit, or tap **Try a sample Sit** (no camera needed).

Data lives on this machine in `server/data/` (a JSON file plus clip files). The phone also keeps your points and nickname in its own browser storage, so a debug APK still works if the server isn’t running.

## Debug Android APK

A debug APK (not for Play) can be built on the box:

```bash
source ~/android-env.sh
export JAVA_HOME=$HOME/jdk21 PATH=$HOME/jdk21/bin:$PATH
cd /workspace/stishsits-app
npx cap sync android
cd android && ./gradlew assembleDebug
```

The APK lands at `android/app/build/outputs/apk/debug/app-debug.apk`. It is debug-signed. Do not upload it to Play.

## Screenshots

Saved in `screens/` after a local run.

## What this is not

- Not deployed to stishsits.com
- No Algorand, Pera, wallets, or tokens
- Android 1.1.0 (versionCode 4): native Google sign-in + Play Billing; loads https://stishsits.com/app/ (www/ is only the offline page)
- No Apple build yet (ARMOOK enrollment is waiting on D&B)

## Play release build

A Play-signed AAB is built with:

```bash
/workspace/stishsits-app/scripts/build-release.sh
```

That script reads the upload keystore from `/home/box/secure/stishsits-android/` (never print those passwords), writes a gitignored `android/keystore.properties`, syncs the current `www/` snapshot, and copies `store/StishSits-<version>.aab` plus a sideload APK. Listing copy, Console answers, and screenshots are in `store/`. Rebuild after feature work in `www/` merges. Do not upload a debug APK to Play.

