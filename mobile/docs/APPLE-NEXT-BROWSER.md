# Apple: what's left in App Store Connect (next browser session)

Updated Dec 5, 2026, 11:58 PM CT. Everything on the Apple side that doesn't need the app's pages is done.

Done:
- Paid Apps agreement, banking and W-9 are Active; DSA trader status is Active.
- Bundle ID `com.armook.stishsits` has Sign in with Apple and In-App Purchase.
- App record: StishSits, SKU `stishsits-ios-1`, Apple ID **6843572054**.
- The three consumables exist and are in "Prepare for Submission":
  - `sits_300` $2.99 (6843572628)
  - `sits_600` $4.99 (6843572886)
  - `sits_1500` $9.99 (6843573377)
- Server Notifications URL is set (production and sandbox).
- Build **1.1.0 (4)** was uploaded to App Store Connect by GitHub Actions run 47614917527. It shows under TestFlight after Apple finishes processing, usually 5–30 minutes.
- stishsits.com has the in-app purchase key. The packs endpoint reports enabled, so App Review sees live packs.

Still needs Eric: **a phone number for App Review contact** (step 9). It is not shown publicly.

Paths below are relative to this repo; the screenshots and copy are in `mobile/store/app-store/`.

Go to https://appstoreconnect.apple.com, sign in as the Account Holder, open **Apps**, then **StishSits**.

## 1. Check the build arrived

1. Open **TestFlight**. Under **iOS Builds**, build **1.1.0 (4)** should read **Ready to Submit** or **Ready to Test** (not "Processing").
2. If it shows **Missing Compliance**: click **Manage**, choose **None of the algorithms mentioned above** (the app declares `ITSAppUsesNonExemptEncryption = NO`, so this normally doesn't appear), click **Save**.
3. If nothing is there after 45 minutes, tell the bot to check run 47614917527 and the email from Apple.

## 2. App Information (left sidebar → General → App Information)

1. Subtitle: `Sit still. Catch the funny.`
2. Category: Primary **Games**, subcategory **Casual**. Secondary **Entertainment**.
3. Content Rights: **No**, it doesn't contain third-party content. Players post their own clips.
4. **Age Rating** → **Edit**. Answer:
   - User-Generated Content: **Yes**
   - Messaging and Chat: **No**
   - Contests: **Yes**
   - Gambling, Simulated Gambling, Loot Boxes: **No**
   - Profanity or Crude Humor: **Infrequent/Mild**
   - Everything else: **None**
   - 18+ / age assurance: **Yes**
   - Expected result **18+**. If it shows lower, use **Override to a higher rating: 18+**. Click **Done**.
5. Check **App Store Server Notifications** shows `https://stishsits.com/app/api/index.php?r=/api/apple/notify`, Version **2**, for Production and Sandbox.
6. Click **Save**.

## 3. App Privacy (sidebar → Trust & Safety → App Privacy)

1. Privacy Policy URL: `https://stishsits.com/privacy/`
2. **Get Started**, then **Yes, we collect data**. Tick, with each one **Linked to the user: Yes**, **Used for tracking: No**, purpose **App Functionality**:
   - Contact Info → **Email Address**
   - User Content → **Photos or Videos**
   - User Content → **Other User Content**
   - Identifiers → **User ID**
   - Purchases → **Purchase History**
3. Leave everything else unticked. Click **Publish**.

## 4. Pricing and availability

1. Sidebar → **Pricing and Availability**. Price **USD 0.00 (Free)**.
2. Availability: **United States** only (matches Play), or all countries if Eric prefers. Click **Save**.

## 5. Version page (sidebar → iOS App → the version "Prepare for Submission")

1. Change the **Version** number to **1.1.0** so it matches the uploaded build. (If it says 1.0, click the number and type 1.1.0.)
2. **Screenshots**. Under **iPhone 6.9" Display** drag in the six files from `mobile/store/app-store/screenshots/6.9in-1320x2868/`, in this order: `01-home`, `02-rules`, `04-result`, `05-wall`, `08-sits-packs`, `09-sign-in`. If Connect offers a **6.5"** slot, do the same from `6.5in-1284x2778/`. If it doesn't, the 6.9" set is enough. iPad isn't needed.
3. **Promotional Text**: copy from `mobile/store/app-store/LISTING.md` (section "Promotional text").
4. **Description**: copy the whole "Description" section from `LISTING.md`.
5. **Keywords**: `party game,funny,camera,sit still,challenge,clips,friends,stare,dare,laugh,daily,scoreboard`
6. **Support URL**: `https://stishsits.com/`
7. **Marketing URL**: `https://stishsits.com/`
8. **Copyright**: `2026 ARMOOK LLC`
9. **Build**: click **Add Build** (or the **+** next to Build), choose **1.1.0 (4)**, click **Done**. Answer export compliance **No** if asked.
10. **In-App Purchases and Subscriptions** (a section lower on the same page): click **+**, tick **sits_300**, **sits_600** and **sits_1500**, click **Done**. All three must be attached, because the first IAPs only go through with a version.
11. **Version Release**: **Manually release this version**.

## 6. App Review Information (same page, lower down)

1. Sign-in required: **leave unticked.** The app works with no account. Sign in with Apple and email codes are optional, so no demo account is needed.
2. Contact: First name **Eric**, last name **Binkley**, email **eric@armook.com**, phone: **ask Eric for a number (blocker)**.
3. Notes, paste:

```
StishSits is an 18+ camera party game: hold still on camera, say a silly word when asked, and get a time score. No account needed to play.
- Rules are shown before the first Sit (tap "Sit").
- Wall: user posts can be reported (Report), blocked (Block, which hides that player's posts and comments), and owners can delete their own posts. Reports come to us at info@stishsits.com and we remove posts that break the rules.
- SITS are in-game points only, with no cash value. Packs are consumable In-App Purchases (sits_300, sits_600, sits_1500), bought on the You tab > "Get more SITS". No other payment methods in the iOS app.
- Sign-in options: Sign in with Apple, or a code sent by email. Account deletion: You tab > "Delete my account".
- Apple is not a sponsor of StishSits challenges or prizes and is not involved with them in any way.
Camera and microphone are used on-device during a Sit; nothing is uploaded unless the player chooses to post.
```

4. Click **Save** at the top right.

## 7. Check each in-app purchase (sidebar → Monetization → In-App Purchases)

1. Open each of the 3. Its status should be **Ready to Submit**. If it says **Missing Metadata**, open it and fill what's flagged (usually the review screenshot):
   - Upload `mobile/store/app-store/screenshots/6.5in-1284x2778/08-sits-packs.png` under **Review Information** → **Screenshot**.
   - Review notes: `In-game points only. No cash value. Used for cosmetic backdrops and extra daily tickets.`
2. **Save**.

## 8. TestFlight testers

Testers: binkley50@gmail.com, eric@armook.com, eric@hochacool.com, chopperready@gmail.com, roseannaragland603085@gmail.com.

**Internal group (fastest, no Apple review).** Only for people who are users of the ARMOOK App Store Connect team.

1. **Users and Access** → **+** for each person. Role **Customer Support**, Apps: **StishSits** only. They accept the email invite.
2. **TestFlight** → **Internal Testing** → **+**. Group name `ARMOOK internal`, tick **Enable automatic distribution**, add the users.

**External group (for anyone not added as a user, e.g. the Gmail testers).**

1. **TestFlight** → **External Testing** → **+**. Name `Friends`.
2. Add the email addresses. Choose build **1.1.0 (4)**.
3. **Test Information**: feedback email `info@stishsits.com`, privacy URL `https://stishsits.com/privacy/`, and paste the review notes from step 6.
4. **Submit for Review** (Beta App Review, usually under a day).

Each tester installs **TestFlight** from the App Store and opens the invite. Sandbox purchases are free in TestFlight.

## 9. Before submitting

1. Install the TestFlight build on an iPhone and do a quick pass: tap Sit, post a snapshot, tap Block on someone else's post, Sign in with Apple, buy the 300 pack (sandbox, free), and delete the test account.
2. Tell the bot if anything fails; it can fix and rebuild (**Actions → iOS build → TestFlight → Run workflow**).

## 10. Submit for review

1. Back on the version page, check there are no red warnings (phone number in step 6 filled in).
2. Click **Add for Review**, then **Submit to App Review**.
3. Apple's review usually takes 1–2 days. Once approved, click **Release This Version** (we chose manual release).

Common rejection to watch for: guideline 4.2 (website wrapper). If it appears, reply in **Resolution Center** that the app uses the camera with on-device face checks, StoreKit purchases and native Sign in with Apple.
