# StishSits — Play Console form answers

Use these as the answers in Play Console. They match the live privacy policy at https://stishsits.com/privacy/. If a later app update collects more data (for example rewarded ads, an AI song uploaded to a model, or a signed-in account), update Data safety and the privacy policy before you ship that update.

App: StishSits (`com.armook.stishsits`) by ARMOOK LLC. Contact: info@stishsits.com.

## Privacy policy URL

https://stishsits.com/privacy/

Also attach or link Terms: https://stishsits.com/terms/

## App access

If Play asks whether the app has any parts that are restricted (login, 18+ gate, paid features):

- There is no account sign-in in this first release. Players pick a nickname.
- An 18+ rules screen must be agreed before the first Sit. Reviewers can open the app, agree to the rules with a test nickname, and use Sit (camera) or “Try a sample Sit” (no camera).
- Purchases are optional. Free tickets are enough to play and to compete.
- Leave test login credentials blank unless a later build adds a required account.

## Ads declaration

**Does this app contain ads? No.**

Rewarded ads are planned as a later, optional way to earn bonus SITS, but they are not in the first Play build. Leave this as No. When rewarded ads actually ship, change the declaration to Yes *before* that production release, and update Data safety if the ad SDK collects device IDs or ad data.

## News app / COVID / other declarations

- News app: **No**
- COVID-19 contact tracing: **No**
- Government or political: **No** (unless a later form asks something more specific — answer No)
- Financial features: the app sells in-game points through Google Play Billing only. It does not offer banking, crypto, or real-money wallets.
- Crypto: **No**. SITS are not a cryptocurrency.

## Target audience and content

- Designed for children: **No**
- Target age group: **18 and older** only
- Store listing appeal: adults, not children
- Appeals to children even if 18+ is selected: **No**
- Families Policy / Designed for families: **No**

## Data safety

**Data collected and shared:** not sold, not used for advertising or tracking in this release, not shared with third parties for advertising.

### Data types

- **Personal info — User IDs / other identifier:** a nickname the player types, and a device identifier used so the same phone can keep its SITS, tickets, and “this is my post” status. Purpose: App functionality, Account management (the in-app profile). Linked to the user. Optional nickname; the app still works if they pick a generic one.
- **Personal info — Name:** only if you treat the nickname as a name. If the form wants a strict “legal name”: **No**. Nickname is covered under User IDs or User-generated content.
- **Personal info — Email:** **No** in the app itself. Players may email info@stishsits.com for support or deletion. That mail is handled as support, not collected in the app.
- **Photos and videos:** Camera is used for the Sit. Face checks and clip recording are processed **on the device**. Clips stay on the phone unless the player chooses to post one to the Scroller Wall or share it. Purpose: App functionality. Posted clips are user-generated content and are linked to the poster (nickname / device). Not used for advertising.
- **Audio:** **No** in this build. The camera is opened with audio off, and clips are video captures. Do not declare microphone audio until a later build records it.
- **User-generated content:** Wall posts (video clips plus optional captions), comments, and likes. Purpose: App functionality. Linked to the user. Players can delete their own posts in the app. Other people can report posts, which hides them.
- **Financial info — Purchase history:** Google Play product IDs, purchase tokens, and order IDs, so the server can credit the correct SITS pack. Purpose: App functionality, Account management. Linked to the user. We do not collect credit card numbers (Google Play handles payment).
- **App activity — In-app actions / other user-generated content:** Sit scores, daily challenge entries, SITS balances, backdrop unlocks, and similar game activity needed to run the app. Purpose: App functionality. Linked to the user.
- **App info and performance:** Crash logs / diagnostics only if Play’s standard crash reporting is later turned on. Not used for advertising. Leave off until that is actually enabled.
- **Device or other IDs:** Yes — a device identifier used to keep the player’s progress and to authorize delete on their own posts. Purpose: App functionality. Linked to the user. Not used for advertising or tracking.

### Security and practices

- **Encryption in transit:** **Yes** (HTTPS).
- **Users can request that data be deleted:** **Yes**. They can delete their own Wall posts in the app. For a full deletion of stored clips, nickname, device records, and purchase history, email **info@stishsits.com**. If an in-app “delete my data” control is added later, list it here too.
- **Data deletion URL (if asked):** you can also point people to the privacy policy (https://stishsits.com/privacy/) and the contact address. There is no separate public delete-account page yet (unlike RockSong).
- **Users can request a data export:** **Yes**, by emailing info@stishsits.com. Say so in the form if it asks.
- **Committed to Play Families Policy:** **No** (not a kids app).
- **Data is sold, or used for advertising / tracking / advertising personalization:** **No**.
- **Independent security review:** **No**.

### Third-party processors (service providers, not “sold”)

- Hosting for the website, API, and posted clips
- Google Play (Android purchases and distribution)
- If an AI song feature later sends a face-derived description or clip still to a model provider, disclose that provider here and in the privacy policy *before* that feature ships. Do not declare it until it is actually in the build you are submitting.

## Content rating (IARC questionnaire) — proposed answers

Category: **Game** (Casual / party). Not a casino game.

- Violence, blood, gore: **No**
- Sexual content / nudity: **No** (and the rules ban rude or harmful posts; still mark No for app-provided content)
- Language / profanity / crude humour: **No** for app-provided prompts. User comments could include language we don’t write. If the form has a separate UGC question, answer that honestly (Yes to UGC). Don’t volunteer “the app includes profanity.”
- Controlled substances (drugs, alcohol, tobacco): **No**
- Gambling / simulated gambling / real-money prizes: **No**. Daily prizes are more SITS, never cash. SITS cannot be cashed out. Packs are a fixed amount of points at a fixed price, not a bet.
- Paid randomized items / loot boxes: **Mostly no.** Specific backdrops are a known item at a known SITS price. **“Surprise me”** spends a known amount of SITS (100) for a random backdrop. That is a cosmetic randomizer, not a cash prize. If the questionnaire asks specifically about paid random items, answer **Yes** and describe it as a random cosmetic backdrop at a disclosed price, or (cleaner for review) change “Surprise me” before launch so it only picks from free or already-owned backdrops. Flag this with Eric before submitting the questionnaire.
- Fear / horror: **No**
- Discrimination / hate: **No**
- User-generated content shared with others: **Yes** — players can post 5-second clips and captions to the Scroller Wall, and other players can see them, like them, and comment. The app includes report (hides the post) and owner-delete. Rules: 18+, no kids in clips, no rude or harmful posts.
- Users can interact or exchange information: **Yes** — likes and comments on the Wall. No private chat or DMs in this release.
- Shares location: **No**
- Digital purchases: **Yes** — SITS packs through Google Play Billing ($0.99 / $4.99 / $9.99). Optional. Not required to play or to compete.
- Unrestricted internet: the app uses the network for the Wall and purchases, but does not open a general-purpose browser to arbitrary sites as a feature.

Expected IARC/Play rating: Teen is likely once UGC and social features are declared. The store target audience is still 18+. Those are separate settings — do not lower the target audience to match a Teen rating.

## Government / export / US policies

When creating the app, accept the Play Developer Program Policies and US export laws, as with RockSong.

## App category and tags

- App or game: **Game**
- Category: **Casual**
- Alternative if they prefer not to list it as a game: Entertainment
- Tags: party game, funny videos, camera, sit still, challenges, social, short clips
