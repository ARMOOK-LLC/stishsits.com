# StishSits — Google Play listing pack

Prepared 2026-11-22, 1:00 AM CST (America/Chicago) for the ARMOOK LLC organization Play account.

- App name: **StishSits**
- App ID: `com.armook.stishsits`
- Version for this dry-run AAB: **1.0.0** (versionCode **3**)
- Target API: **36** (required for new Play apps and updates as of 2026-08-31)
- Contact: info@stishsits.com
- Website: https://stishsits.com/
- Privacy policy: https://stishsits.com/privacy/
- Terms: https://stishsits.com/terms/

Wording rules: SITS are in-game points. Prizes are more SITS or tickets. Do not mention cash, cash value, or cashing out in the listing — that wording belongs only in the Terms (https://stishsits.com/terms/). Never call SITS a token, crypto, or a coin. No wallets, no Algorand, no Pera. Buying is optional — free tickets are always enough to compete.

This AAB is a **dry run** from the www/ snapshot on the box when the store pack was built. Rebuild with `scripts/build-release.sh` after the remaining store features merge, and bump `versionCode` if this file was already uploaded to Play.

## App name (30)

StishSits

## Short description (80 max — 75 characters)

Sit still. Share the funny moment. 18+ party game with in-game SITS points.

## Full description (4000 max)

Sit still. Share the funny moment.

StishSits is a light party game for people 18 and older. Hold still on camera for as long as you can. We'll catch the start, the end, and the face-itch in a 5-second clip. Then you can keep it on your phone, share it, or post it to the Scroller Wall.

HOW IT WORKS
• Sit: keep your face in the camera and hold still. If you wiggle too much, the sit ends — that's the game.
• Funny moments: now and then the game asks you to blink, smile, look left, or say a silly word out loud. That's the clip. Have fun with it.
• Clips: every sit can give you a short start, end, and funny-moment video. They stay on your phone until you choose to post or share them.
• Wall: post a clip to the Scroller Wall, then like, comment, share, report, or delete your own posts.
• Backdrops: sit on a beach, at a concert, in a field, or somewhere more exotic. A couple are free. Others unlock with SITS. "Surprise me" drops you in a random spot.
• You: pick a nickname, see your best time, and spend SITS on fun extras.

SITS AND WHAT YOU CAN BUY
SITS are points inside the game.

You start with free SITS and 3 free daily challenge tickets. You never need to buy anything to play or to compete. Prizes on the daily board are more SITS or tickets.

If you want extras, you can buy a SITS pack through Google Play:

• 100 SITS — $0.99
• 600 SITS — $4.99 (most popular)
• 1,500 SITS — $9.99 (best value)

Use SITS for cosmetic extras such as backdrops. Purchased SITS are not a way to buy a win.

18 AND OLDER
You must be 18 or older to use StishSits. No kids in clips. No rude or harmful posts. Be kind in comments. You can report anything that doesn't belong, and you can delete anything you posted.

Play safe. Parked cars only — never while driving. Don't do anything that could hurt you.

PRIVATE BY DEFAULT
Your camera is used to run the Sit on your device. Video stays on your phone unless you later choose to post a clip to the Wall or share it. Face checks happen on the device.

Questions? Email info@stishsits.com.
StishSits is made by ARMOOK LLC.

## Graphics

| Asset | Path | Size |
|---|---|---|
| Hi-res icon | `icon-512.png` | 512×512, 32-bit PNG, no transparency, full-bleed (Play applies the mask) |
| Feature graphic | `feature-graphic-1024x500.png` | 1024×500 |
| Phone 1 — home | `screenshots/01-home.png` | 1080×1920 |
| Phone 2 — 18+ rules | `screenshots/02-rules.png` | 1080×1920 |
| Phone 3 — funny prompt during a Sit | `screenshots/03-sit-prompt.png` | 1080×1920 |
| Phone 4 — result and 5-second clips | `screenshots/04-result.png` | 1080×1920 |
| Phone 5 — Scroller Wall | `screenshots/05-wall.png` | 1080×1920 |
| Phone 6 — beach backdrop | `screenshots/06-backdrop-beach.png` | 1080×1920 |
| Phone 7 — unlock a backdrop with SITS | `screenshots/07-backdrop-unlock.png` | 1080×1920 |
| Phone 8 — SITS packs | `screenshots/08-sits-packs.png` | 1080×1920 |

Use all 8 if the Console allows it. Minimum is phones 1–4. 2 (rules) and 8 (packs) help reviewers see the 18+ language and that SITS are just game points.

The packs screenshot had a Stripe test-mode line in the source capture; that line was painted out so it does not appear on the listing.

**Category:** Games / Casual (alt: Entertainment)
**Tags to try:** party game, funny videos, camera game, sit still, challenges, social, short clips
**Contact email:** info@stishsits.com
**Website:** https://stishsits.com/
**Privacy policy:** https://stishsits.com/privacy/
**Terms:** https://stishsits.com/terms/
**Phone:** leave blank
**Developer name:** ARMOOK LLC

## Target audience

Designed for adults 18 and older. In Play Console, set the target age group to **18 and older**. Do not select “Designed for children” or any primarily-under-18 audience. This is not a kids app and must not go through Families Policy as a designed-for-kids app. The in-app rules screen already requires a confirmation that the player is 18+.

## Store artifacts for upload

- Dry-run AAB (Play upload format): `StishSits-1.0.0.aab` — rebuild after feature work merges, before the real upload if www/ has changed
- Sideload APK for Eric only: `StishSits-1.0.0.apk` — not for Play
- Upload certificate (public only): `upload_certificate.pem`
- Console answers: `PLAY_CONSOLE_ANSWERS.md`
- Click-steps, testers, and billing: `PLAY_CONSOLE.md`

The upload keystore and passwords are **not** in this folder. They live at `/home/box/secure/stishsits-android/` (chmod 700/600). Never print the passwords. Never reuse the RockSong key.
