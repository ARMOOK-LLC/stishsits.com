# StishSits on the App Store: click-by-click runbook

Last updated Dec 5, 2026, 9:05 PM CT. For Eric (ARMOOK LLC, Apple team id `FBHGHV44R4`).

These steps need Eric. They require Apple ID sign-in with 2FA, the legal agreements, and the money settings. The code side is already finished:

- the app's iOS project is in `mobile/ios/`
- the server code is live on stishsits.com but inert until it has keys
- the cloud build is `.github/workflows/ios-testflight.yml`

Do the steps in order. Each step says what to send back to the bot. Send keys and files as files, never as chat text.

| Thing | Value |
|---|---|
| Bundle ID | `com.armook.stishsits` |
| App name | StishSits |
| SKU | `stishsits-ios-1` |
| Version | 1.1.0 (the build number is the GitHub run number) |
| IAP product IDs | `sits_300`, `sits_600`, `sits_1500` (consumable) |
| Server Notifications URL (v2) | `https://stishsits.com/app/api/index.php?r=/api/apple/notify` |
| Support / contact | info@stishsits.com |
| Privacy | https://stishsits.com/privacy/ |
| Terms (EULA) | https://stishsits.com/terms/ |

---

## 0. Agreements, banking and tax (do this first; IAP can't be sold without it)

1. Go to https://appstoreconnect.apple.com and sign in as the ARMOOK LLC Account Holder.
2. Open **Business** (in older layouts, **Agreements, Tax, and Banking**).
3. **Paid Apps** agreement: if its status isn't **Active**, click **View and Agree to Terms**. The Account Holder has to accept it.
4. **Bank Accounts**: click **Add**, enter the ARMOOK LLC business checking account, and assign it to Paid Apps.
5. **Tax Forms**: click **Set Up Tax Forms** and complete **U.S. Form W-9** for ARMOOK LLC with its EIN. Leave the other countries alone unless Apple asks.
6. Wait for Paid Apps to show **Active**. This can take hours to a day. IAP products sit at "Missing Metadata" or "Waiting" until it is Active. Sandbox purchases in TestFlight still work before then.

Check: Business shows Paid Apps **Active**, with a bank account and W-9 listed.

## 1. Bundle ID with Sign in with Apple and In-App Purchase

1. Go to https://developer.apple.com/account and open **Certificates, IDs & Profiles**, then **Identifiers**.
2. If `com.armook.stishsits` already exists, open it. Otherwise click **+**, choose **App IDs**, then **App**, and click **Continue**.
   - Description: `StishSits`
   - Bundle ID: **Explicit**, `com.armook.stishsits`
3. Under **Capabilities**, tick:
   - **Sign In with Apple**. Click **Edit** and choose **Enable as a primary App ID**.
   - **In-App Purchase** (ticked by default)
   - Leave Push, iCloud and the rest off.
4. Click **Continue**, then **Register** (or **Save**).

## 2. Sign in with Apple key (optional but recommended: lets the server revoke Apple sign-in when a player deletes their account)

1. In **Keys**, click **+**.
2. Name: `StishSits SIWA`. Tick **Sign in with Apple**, click **Configure**, choose primary App ID `com.armook.stishsits`, and click **Save**.
3. Click **Continue**, then **Register**, then **Download**. You get `AuthKey_XXXXXXXXXX.p8`, and you can download it only once.
4. Send the bot:
   - the file, renamed to `stishsits-apple-siwa.p8`
   - the **Key ID** (10 characters)

## 3. App record in App Store Connect

1. Go to https://appstoreconnect.apple.com and open **Apps**, then **+**, then **New App**.
   - Platforms: **iOS**
   - Name: `StishSits`. If the name is taken, use `StishSits: Sit Still`.
   - Primary language: English (U.S.)
   - Bundle ID: `com.armook.stishsits`
   - SKU: `stishsits-ios-1`
   - User Access: **Full Access**
2. Click **Create**.
3. Open the app, go to **App Information**, and copy the **Apple ID** (a long number, for example 6755…). Send it to the bot; it goes in `STISH_APPLE_APP_ID`.
4. Also in App Information:
   - Category: **Games**, subcategory **Casual**. Secondary: **Entertainment**.
   - Content Rights: **No, it does not contain, show, or access third-party content**. Players post their own clips.
   - Age Rating: see step 9.
   - License Agreement: leave as Apple's standard EULA. Our Terms are linked in the description.

## 4. App Store Connect API key (for the cloud build and TestFlight upload)

1. Go to **Users and Access**, then **Integrations**, then **App Store Connect API**, then **Team Keys**.
   - The first time, click **Request Access** and accept.
2. Click **+** (Generate API Key).
   - Name: `StishSits CI`
   - Access: **Admin**. Admin is needed so the build can create the signing certificate and profile by itself. **App Manager** is enough if you also give the bot a distribution certificate and profile (step 5b).
3. Click **Generate**, then **Download API Key**. You get `AuthKey_XXXXXXXXXX.p8`, and you can download it only once.
4. Copy:
   - the **Key ID** (shown in the row)
   - the **Issuer ID** (shown above the table)
5. Send the bot the .p8 file, the Key ID and the Issuer ID. The bot puts them only in GitHub Actions secrets: `ASC_KEY_P8` (base64), `ASC_KEY_ID`, `ASC_ISSUER_ID`.

## 5. In-App Purchase key (lets the server check purchases and refunds)

1. Go to **Users and Access**, then **Integrations**, then **In-App Purchase**, then **Generate In-App Purchase Key** (or **+**).
   - Name: `StishSits server`
2. Click **Download**. You get `SubscriptionKey_XXXXXXXXXX.p8`, and you can download it only once.
3. Send the bot:
   - the file, renamed to `stishsits-apple.p8`
   - the **Key ID**
   - the **Issuer ID** (same as step 4)

The bot stores it on the web host at `~/private_html/stishsits-apple.p8` (outside the website, never in git). It then turns on sales in `~/private_html/stishsits-apple.env`.

### 5b. (Only if the API key is App Manager) Distribution certificate and profile

1. **Certificates**: click **+**, choose **Apple Distribution**, and upload a CSR. The bot can make the CSR. Download the .cer, then export a .p12 with a password from Keychain on any Mac, or let the bot build it from the CSR key.
2. **Profiles**: click **+**, choose **App Store Connect**, pick App ID `com.armook.stishsits`, pick that certificate, name it `StishSits App Store`, and download it.
3. Send the bot the .p12, its password and the .mobileprovision. They go only in the GitHub secrets `IOS_DIST_P12`, `IOS_DIST_P12_PASSWORD` and `IOS_PROFILE`.

## 6. The 3 SITS packs (consumable In-App Purchases)

In the app, go to **Monetization**, then **In-App Purchases**, then **+**. Make one of these per row:

| Type | Reference name | Product ID | Price (USD) | Display name | Description |
|---|---|---|---|---|---|
| Consumable | 300 SITS | `sits_300` | $2.99 | 300 SITS | 300 in-game SITS points for extras. |
| Consumable | 600 SITS | `sits_600` | $4.99 | 600 SITS | 600 in-game SITS points. Most popular. |
| Consumable | 1,500 SITS | `sits_1500` | $9.99 | 1,500 SITS | 1,500 in-game SITS points. Best value. |

For each one:

1. **Availability**: all countries, or the US only if you want to start small.
2. **Price Schedule**: click **Add Pricing**, choose base country **United States** at the price above, and let Apple fill the other countries.
3. **App Store Localization**: English (U.S.), with the display name and description above.
4. **Review Information**: upload the packs screenshot `mobile/store/app-store/screenshots/6.5in-1284x2778/08-sits-packs.png`. Review note: `In-game points only. No cash value. Used for cosmetic backdrops and extra daily tickets.`
5. **Tax Category**: leave it at the default (match to parent app).
6. Click **Save**. Status should read **Ready to Submit**.

If Apple says a product ID is already in use: product IDs only need to be unique within this team, so this should not happen. If it does, use `com.armook.stishsits.sits_300` and so on, and tell the bot, because the server needs a one-line mapping change.

The first IAPs must be submitted **with** the first app version. On the version page, under **In-App Purchases and Subscriptions**, click **+** and add all 3.

## 7. App Store Server Notifications (refunds)

1. In the app, go to **General**, then **App Information**, then **App Store Server Notifications**.
2. **Production Server URL**: `https://stishsits.com/app/api/index.php?r=/api/apple/notify`, Version **2**.
3. **Sandbox Server URL**: the same URL, Version **2**.
4. Click **Save**.

The server checks Apple's signature on every notification. A refund takes the SITS back, and the balance is never pushed below 0.

## 8. App Privacy

In the app, go to **App Privacy**, then **Get Started**. Answer **Yes, we collect data**, then tick:

| Data type | Linked to the user? | Used for tracking? | Purpose |
|---|---|---|---|
| Contact Info → Email Address | Yes | No | App Functionality (email sign-in codes) |
| User Content → Photos or Videos | Yes | No | App Functionality (clips/snapshots the player chooses to post) |
| User Content → Other User Content | Yes | No | App Functionality (nicknames, comments) |
| Identifiers → User ID | Yes | No | App Functionality |
| Purchases → Purchase History | Yes | No | App Functionality |

- Tracking: **No**. No ads, no ad SDKs and no data brokers.
- Leave everything else unticked. Camera and microphone are used on the device during a Sit and aren't sent unless the player posts a clip.
- Privacy Policy URL: `https://stishsits.com/privacy/`
- Click **Publish**.

## 9. Age rating

On **App Information**, click **Age Rating**, then **Edit**. Answer honestly:

- User-Generated Content: **Yes**. Players post clips and comments, and the app has report, delete and **Block**.
- Messaging and Chat: **No**. Comments are public; there are no private messages.
- Contests: **Yes**. There is a daily board, and prizes are more SITS or tickets only.
- Gambling, Simulated Gambling, Loot Boxes: **No**.
- Profanity/Crude Humor: **Infrequent/Mild**, because of player posts.
- Everything else: **None**.
- Age Assurance / "intended for 18+": **Yes**. The app requires an 18+ confirmation on the rules screen.

The result should be **18+**. If the questionnaire comes out lower, choose **Override to higher age rating: 18+**.

## 10. Version page (1.1.0)

In the app, open **iOS App**, then **1.0 Prepare for Submission**, and set the version to **1.1.0**.

- **Screenshots**: drag in the files listed in `mobile/store/app-store/LISTING.md`.
  - **6.9" display**: `screenshots/6.9in-1320x2868/`
  - **6.5" display**: `screenshots/6.5in-1284x2778/`
  - The order is 01-home, 02-rules, 04-result, 05-wall, 08-sits-packs, 09-sign-in.
  - iPad isn't needed; the app is iPhone-only.
- Promotional text, description, keywords, support URL and marketing URL: copy them from `LISTING.md`.
- Copyright: `2026 ARMOOK LLC`
- **Build**: after step 12 uploads one, click **+** and pick it.
- **In-App Purchases**: add all 3 (step 6).
- **App Review Information**:
  - Sign-in required: **No**. Players can play as a guest; Sign in with Apple and email codes are optional.
  - Contact: Eric Binkley, eric@armook.com, plus a phone number (**Eric must enter this; Apple requires it and it isn't shown publicly**).
  - Notes (paste):

```
StishSits is an 18+ camera party game: hold still on camera, say a silly word when asked, and get a time score. No account needed to play.
- Rules are shown before the first Sit (tap "Sit").
- Wall: user posts can be reported (Report), blocked (Block — hides that player's posts and comments), and owners can delete their own posts. Reports come to us at info@stishsits.com and we remove posts that break the rules.
- SITS are in-game points only, with no cash value. Packs are consumable In-App Purchases (sits_300, sits_600, sits_1500), bought on the You tab > "Get more SITS". No other payment methods in the iOS app.
- Sign-in options: Sign in with Apple, or a code sent by email. Account deletion: You tab > "Delete my account".
- Apple is not a sponsor of StishSits challenges or prizes and is not involved with them in any way.
Camera and microphone are used on-device during a Sit; nothing is uploaded unless the player chooses to post.
```

- **Version Release**: Manually release this version.

## 11. TestFlight testers

The 5 testers are binkley50@gmail.com, eric@armook.com, eric@hochacool.com, chopperready@gmail.com and roseannaragland603085@gmail.com.

**Internal testing** (no Apple review, available right after processing) only works for people who are **users of the ARMOOK App Store Connect team**.

1. Invite each address that should be internal:
   - Go to **Users and Access**, then **+**.
   - Enter first name, last name and email.
   - Role **Customer Support**, which is enough for TestFlight and gives no money or app-edit rights. Under **Apps**, choose StishSits only.
   - Click **Invite**. Each person accepts the email, which creates or links their Apple ID.
2. Go to **TestFlight**, then **Internal Testing**, then **+**.
   - Group `ARMOOK internal`
   - Tick **Enable automatic distribution**
   - Add the 5 users
3. Each tester installs **TestFlight** from the App Store and opens the invite on their iPhone.

If you'd rather not add Gmail people to the team, put them in an **External Testing** group instead:

1. Go to **TestFlight**, then **External Testing**, then **+**, and name the group `Friends`.
2. Add the emails and pick the build.
3. Fill in **Test Information**: feedback email info@stishsits.com, the privacy URL and the review notes above.
4. Click **Submit for Review**. The first build gets a short Beta App Review, usually under a day; later builds of the same version often skip it.

## 12. First cloud build

After step 4's key is in GitHub secrets:

1. On GitHub, go to https://github.com/ARMOOK-LLC/stishsits.com/actions/workflows/ios-testflight.yml.
2. Click **Run workflow**. Leave upload ticked and the version at 1.1.0, then run it.
3. The build takes about 15–25 minutes. The IPA is attached to the run as an artifact, and the build appears in TestFlight about 10–30 minutes later, after Apple processes it.
4. Missing compliance: the app declares it uses no non-exempt encryption (`ITSAppUsesNonExemptEncryption = NO`), so TestFlight shouldn't ask.

## 13. Turn on purchases on the server (the bot does this once it has step 5's key)

`~/private_html/stishsits-apple.env` (mode 600, never in git):

```
STISH_APPLE_KEY_ID=<IAP key id>
STISH_APPLE_ISSUER_ID=<issuer id>
STISH_APPLE_KEY_FILE=stishsits-apple.p8   # relative to ~/private_html
STISH_APPLE_APP_ID=<numeric Apple ID from step 3>
STISH_APPLE_TEAM_ID=FBHGHV44R4
STISH_APPLE_SALES=1
STISH_APPLE_ALLOW_SANDBOX=1      # TestFlight + App Review buy in sandbox; keep on
STISH_APPLE_SIGNIN=1
# optional, from step 2:
STISH_APPLE_SIWA_KEY_ID=<siwa key id>
STISH_APPLE_SIWA_KEY_FILE=stishsits-apple-siwa.p8
# optional Google sign-in on iPhone:
STISH_GOOGLE_IOS_CLIENT_ID=<…apps.googleusercontent.com>
```

Turn this on **before** submitting for review. Otherwise the reviewer sees "SITS packs are paused" and rejects under rule 2.1.

## 14. Optional: Google sign-in on iPhone

1. Go to https://console.cloud.google.com and open the project that holds the Android/web StishSits OAuth clients.
2. Go to **APIs & Services**, then **Credentials**, then **Create credentials**, then **OAuth client ID**.
3. Choose **iOS**, with bundle ID `com.armook.stishsits`, and click **Create**.
4. Send the bot the client ID. It goes in:
   - the GitHub **variable** (not a secret) `GOOGLE_IOS_CLIENT_ID`
   - `STISH_GOOGLE_IOS_CLIENT_ID` on the server

Without it, the iPhone app shows Sign in with Apple and email codes only. That is allowed: rule 4.8 is met by Sign in with Apple.

## 15. Submit

Once steps 0–13 are done and a TestFlight build has been tried on a phone (sit, post, buy a sandbox pack, delete the account):

1. On the version page, click **Add for Review**, then **Submit to App Review**.

Common rejections and what's already handled:

| Rule | Handling |
|---|---|
| 4.8 (Sign in with Apple) | Done |
| 5.1.1(v) (account deletion) | In the app |
| 3.1.1 (no outside payment) | Stripe is hidden on iOS |
| 1.2 (report / block / delete) | Done |
| 5.3 (Apple-not-sponsor line) | In the rules and Terms |

The remaining risk is **4.2 (minimum functionality / web wrapper)**. The app uses the camera, on-device face checks, StoreKit and native sign-in. If Apple raises 4.2 anyway, reply in Resolution Center with those points.
