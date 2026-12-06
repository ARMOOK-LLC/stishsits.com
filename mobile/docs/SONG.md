# Sit Song: AI profile jingle + full song (design + prototype)

Status: **prototype only, not deployed.** Eric's idea (Nov 22, 2026): after a Sit, AI reads your face
"personality" (smiles, blinks, nose twitches, eye color...) and writes a one-of-a-kind song in a random
genre. You get a short profile jingle, and can unlock the full song with SITS.

## How RockSong makes songs (and why we reuse it)

RockSong.app (theme `inc/app-sung.php`, live since Nov 17, 2026) uses two steps:

1. **Lyrics: Grok** (`grok-4.20-0309-non-reasoning`, xAI chat completions, JSON output).
   Key: `private_html/rocksong-xai.key` on the RockSong server.
2. **Singing: Google Lyria** through the Gemini API *Interactions* endpoint
   (`POST https://generativelanguage.googleapis.com/v1beta/interactions` with `background:true`, then
   `GET /interactions/{id}` until `completed`; the MP3 comes back base64 in a `model_output` audio block).
   Clip model `lyria-3-clip-preview` (always 30 s, **$0.04**), full model `lyria-3.5` (~2 min, **$0.08**).
   Key: `private_html/rocksong-gemini.key`. Billing: Google AI Studio **prepaid credit ($50 loaded, auto-reload
   off)**, shared by everything that uses that key. Mureka/Suno code paths exist but have no key.

No new vendor is needed. StishSits uses the same two APIs and the same request shapes, ported to plain PHP+curl
(Cloudways StishSits has no WordPress functions in the app API).

## What was built (all separate files; nobody else's code was edited)

| File | What |
| --- | --- |
| `www/js/song-signals.js` | On-device signal capture from MediaPipe FaceLandmarker blendshapes. Captures nothing until consent. |
| `www/js/song-ui.js` | Pre-Sit consent toggle, then post-Sit "make my jingle" / "unlock full song" card with polling and playback. Not mounted yet. |
| `server-php/song/song-lib.php` | Summary whitelist, kind "stage persona" tags, genre picker (20 genres), Grok lyrics + safety filter + template fallback, Lyria submit/poll, MP3 trim to 18 s (no ffmpeg needed). |
| `server-php/song/song-api.php` | `/api/song/*` routes: start, status (advances the job), full, pay, audio, profile, mine, delete. Per-user lock, consent check, price confirmation, daily caps, charge only on success. |
| `server-php/song/cli-sample.php` | CLI used to make the sample. Not for deploy. |
| `samples/` | Made-up signal summary, the AI lyrics, the 18 s jingle, and the raw 30 s Lyria output. |

### Sample (real, made Nov 22, 2026 12:53 AM CT)
- Input: `samples/sample-summary.json` (made-up "Big E", beach backdrop, 47 s, 6 smiles, 3 nose twitches, hazel eyes).
- Lyrics: `samples/sample-lyrics.json`. Grok wrote "Big E's Beach Shanty" (sea shanty), jingle chorus + full song.
- Audio: **`samples/sample-jingle.mp3`** (18.0 s profile jingle) and `samples/sample-jingle-raw30s.mp3` (raw 28 s).
  Lyria took 14 s. Cost ≈ $0.042 on the RockSong prepaid Gemini credit + a fraction of a cent on xAI.
- How it ran: the lib + CLI were copied into a private `/tmp` dir on the RockSong server, run there against
  RockSong's key files (keys never left the server or got printed), outputs copied back, `/tmp` dir deleted.
  Nothing in RockSong was changed. The box's own xAI key (`/workspace/private/xai-api-key.txt`) is **disabled**
  (xAI returns 403), so it can't be used.
- Note: this sample used the earlier prompt and refers to "Big E" as "he". The current prompt (not re-run)
  bans gender guesses and treats summary text as data only.
- Local API test (mock audio, no paid calls): consent required → free jingle queued → second job blocked →
  done → owner + share-token playback OK, no-token 403 → full song needs price confirmation → charged 150 only
  after audio existed → re-roll needs `acceptPrice:25`, charged 25 on success.

## Flow

1. **Before the Sit:** player opts in with `mountSongConsent()`. Text: *"Make my Sit Song: StishSits AI turns
   a short text summary of this Sit (nickname, smiles, blinks, eyebrow raises, nose twitches, a guess at your
   eye color, your backdrop and how long you sat) into a song. For songs, only this text goes to the AI
   providers, never video or face pictures. This is a playful stage persona, not a real personality assessment."*
   If they don't opt in, `createSongSignals({ consent: false })` captures nothing.
2. **During the Sit**, only if opted in: `song-signals.js` counts smiles, blinks, nose twitches (`noseSneer*`),
   eyebrow raises, big mouth, cheek puffs, tongue out and look-aways, with count, total and longest time. It
   samples iris pixels only to keep one color word, and adds the game's funny moments, backdrop and nickname.
   Missing face data is not counted as a blink, stare or look-away.
3. **After the Sit**, the phone sends only that ~1 KB JSON. The server whitelists and clamps every field.
   Free-text funny moments are limited to 60 safe characters each.
4. The server picks a **random genre** (never the same as last time): country, rap, opera, polka, metal, sea
   shanty, 80s synth, disco, reggae, mariachi, barbershop, bluegrass, k-pop, punk, lullaby, gospel, surf rock,
   jazz swing, yodel, Broadway. Style lines describe sound only, with no artist names.
5. **One Grok call** writes the title, a 4-line chorus (the jingle) and the full song, so both match. The
   system prompt treats user data as data, never instructions. It allows gentle, kind teasing only, and bans
   age, wrinkles, weight, body, looks, race, ethnicity, nationality, health, disability, religion, politics,
   sex, money, gender guesses, real people, brands and artists. A word filter rejects outputs, retries once,
   then falls back to a safe template.
   *Eric mentioned wrinkles: we deliberately don't detect or sing about them.*
6. **Lyria** sings the chorus with `lyria-3-clip-preview`, and the server cuts it to **18 s** at an MP3 frame
   boundary (the browser fades the last 1.5 s). The full song uses `lyria-3.5` with the stored full lyrics.
7. Audio goes in `private_html/stishsits-app-data/songs/u_<hash>/` and is served only through
   `/api/song/audio` (owner, or anyone holding that song's share token, for Wall/profile sharing).

## Money

### Cost per song (real dollars, Nov 2026 list prices)
| Item | Cost |
| --- | --- |
| Lyrics (Grok, ~630 in / ~250–600 out tokens at $1.25/$2.50 per 1M) | ≈ $0.002 |
| Profile jingle (Lyria 3 Clip) | $0.04 |
| **Jingle total** | **≈ $0.042** |
| **Full song** (Lyria 3.5; lyrics already written) | **$0.08** |
| Jingle + full | ≈ $0.12 |

Assume failed or retried jobs may still bill, so budget about +25%. Hosting and storage are negligible:
about 430 KB per jingle and about 3 MB per full song. 1,000 jingles + 300 full songs ≈ $66 and ~1.3 GB.

### Recommended SITS prices (if a $0.99 pack ≈ 100 SITS)
- **First profile jingle: free** (1 per account, lifetime; it only counts once it comes out). This is the hook.
- **New jingle / re-roll: 25 SITS** (≈ $0.25 vs $0.042 cost).
- **Full song unlock: 150 SITS** (≈ $1.50 vs $0.08 cost; still ~13× after a 30% store fee).
  A dedicated player earns this in a few days of free play, so buying is never required.
- SITS are charged **only after the audio exists**. If the balance drops before then, the song is saved as
  "unpaid" and unlocks with `/api/song/pay`.
- If the purchases worker picks different pack sizes, keep jingle ≈ $0.25 and full ≈ $1.50 in SITS terms.

### Abuse and budget caps (in `song-lib.php`)
- Per user per Chicago day: 3 jingles, 2 full songs. Only one song request runs at a time per user.
- Global per day: 300 jingles + 100 full songs, a worst case of about **$21/day**. Lower these at launch.
- Every paid request must send the exact `acceptPrice` shown to the player.

## Wiring it in (not done; needs the accounts/purchases work first)
1. **sit-engine.js** (owned by others): in `runDetect`, keep the raw result and pass it on:
   ```js
   const raw = lm.detectForVideo(src, ts); opts.onFaceResult?.(raw, src); return landmarksFromResult(raw);
   ```
   In app.js, mount `mountSongConsent()` before the Sit and create `createSongSignals({ consent })` from the
   choice. Pass `onFaceResult: (r, s) => sig.feed(r, s)` and call `sig.noteFunny(p.text)` from `onPrompt`
   and the funny-face pop-ins. At the end, call `mountSongCard(el, sig.finish({...}), { api, url })`.
   If they didn't opt in, `finish()` returns null and the card won't start a song.
2. **api/index.php** (owned by others), before `handle()`:
   ```php
   if (str_starts_with($path, '/api/song')) { require dirname(__DIR__, 3) . '/private_html/stishsits-song/song-api.php'; song_route($path, $dataDir); }
   ```
   Deploy `song-lib.php` + `song-api.php` to `~/private_html/stishsits-song/`, outside the web root.
3. **Accounts/purchases hooks** that the purchases worker defines (the songs code checks for them):
   - `stish_current_user_id(): string` for the signed-in account. Until it exists, the API only works in dev
     mode (`STISHSITS_SONG_DEV=1` with an `X-Stish-User` header). It is off in production.
   - `stish_spend_sits(string $uid, int $amount, string $reason): array{ok, balance?, why?}` is the single spend
     hook, called once per successful part with reason `song_jingle:<id>` or `song_full:<id>`. Without it, paid
     songs return "coming soon" and only the free jingle works.
   - optional `stish_sits_balance(string $uid): int` to stop requests early when the player is short.
4. **Keys on the StishSits server:** `~/private_html/stishsits-gemini.key` and `~/private_html/stishsits-xai.key`
   (chmod 640). See "Needs Eric" below.
5. **Wall/profile:** store `songId` + `share` on a Wall post or the profile. Players use
   `/api/song/audio?id=..&part=jingle&t=<share>` (through the `?r=` rewrite on Cloudways).
6. **Legal:** add one Privacy line about the text-only summary sent to AI audio/lyrics providers (unnamed, as in
   RockSong) and one Terms line saying songs are AI-generated and just for fun.
   Add a **Report song** button (Play AI-content policy).

## Needs Eric (decisions, no new vendor)
- **Keys:** either let StishSits use RockSong's Gemini + xAI keys (fastest; spend is mixed with RockSong's
  $50 Gemini credit, which has auto-reload off, so StishSits could drain RockSong's singing), or **(recommended)**
  create a separate StishSits API key in the same Google AI Studio / xAI accounts for separate tracking and a
  separate kill switch. Either way, keep an eye on the Gemini credit. Both need his sign-in to the consoles.
- Confirm prices: free first jingle, 25 SITS re-roll, 150 SITS full song.

## Risks
- **Face data laws (BIPA in Illinois, Texas CUBI, Washington):** faces are processed on-device only. Only counts
  and a color word leave the phone, and nothing is stored as face geometry. That lowers the risk but doesn't remove
  it; get a quick legal check and keep consent explicit.
- **Tone:** the model could still say something unkind. Mitigations are the strict prompt, the word filter
  and template fallback, a report button, and owner delete.
- **Spend:** a shared prepaid Gemini credit with auto-reload off means songs simply fail, with no charge to
  players, when it runs out. That affects RockSong too if keys are shared. Watch `songs/song.log` and the
  credit.
- **Preview model:** `lyria-3-clip-preview` is a "legacy/preview" model. Swap it with `STISHSITS_JINGLE_MODEL`
  if Google retires it. The cut at 18 s can land mid-word, so the fade-out hides it.
- **Latency:** jingle ~15–25 s and full song ~40–90 s. The UI polls every 5 s and the job fails at 240 s,
  with no charge.
- **Eye color** is a rough guess from a few pixels and is often "brown" or "dark brown" in dim light. That's fine as a fun detail.
- Free SITS can buy songs. Caps limit the cost, so this is about $0.08 of real cost per 150 earned SITS.
