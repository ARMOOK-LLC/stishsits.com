# StishSits SITS sales: pause or roll back (made Nov 22, 2026)

Server: ssh -i ~/.ssh/armook_cloudways grok@159.203.141.162   (app files: ~/public_html, data: ~/private_html/stishsits-app-data)
Config (secrets, never print): ~/private_html/stishsits-stripe.env

## 1. Pause sales only (fast, keeps accounts and SITS)
    sed -i 's/^STISHSITS_SALES=.*/STISHSITS_SALES=off/' ~/private_html/stishsits-stripe.env
The pack list then shows as unavailable and /api/checkout refuses. The webhook keeps working, so any checkout already paid still credits.

## 2. Back to test mode
    sed -i 's/^STISHSITS_STRIPE_MODE=.*/STISHSITS_STRIPE_MODE=test/' ~/private_html/stishsits-stripe.env

## 3. Put the old front end back (keeps server accounts; old UI uses local points again)
    cd ~/public_html && tar xzf ~/private_html/backup-sales-20261122/golive/pre-golive-frontend.tgz
    curl -s -X PURGE -H 'Host: stishsits.com' http://127.0.0.1/app/ ; same for / /terms/ /privacy/

## 4. Full rollback to before sales work (app code AND data as of 12:2x AM Nov 22)
    cd ~ && mkdir -p private_html/backup-sales-20261122/after && tar czf private_html/backup-sales-20261122/after/post-sales-data.tgz private_html/stishsits-app-data
    tar xzf ~/private_html/backup-sales-20261122/pre-sales.tgz -C ~   # check paths with: tar tzf ... | head
WARNING: this throws away server accounts and purchase records made since. Keep the post-sales-data.tgz copy: it has purchases.jsonl you may need for refunds or tax records.

## 5. Stripe (ARMOOK account acct_1UcIg4PimN16GEQn) — only StishSits objects, never RockSong's
- Disable live webhook  we_1UeUoQPimN16GEQnX8zfGsjs  (and test we_1UeULsPimN16GEQnjplon3k5) in Dashboard > Developers > Webhooks
- Archive live products prod_VfqVslMSsorKIL, prod_VfqVfvi6kl62A5, prod_VfqV8TG9MDMp02 (test: prod_Vfpv58slfiDRsv, prod_VfpvzNrLWKYOAe, prod_VfpvWjUEdAg78e)
- Do NOT touch RockSong products (prod_VdlG…) or webhooks we_1UcTjf…, we_1UcIvt….

## 6. Email sign-in codes (Brevo, added 1:20 AM CT Nov 22)
- Turn off: sed -i 's/^STISH_EMAIL_LOGIN=.*/STISH_EMAIL_LOGIN=off/' ~/private_html/stishsits-stripe.env   (the email box disappears; player codes still work)
- Remove the key copy: rm ~/private_html/stishsits-brevo.key   (original stays in backup-1025/secrets-move/brevo.json)
- Old code/config: ~/private_html/backup-sales-20261122/brevo/{sales.php.pre-brevo,stishsits-stripe.env.pre-brevo}
- Swap to Amazon SES later: set STISH_SMTP_HOST=email-smtp.<region>.amazonaws.com, STISH_SMTP_USER=<SES SMTP user>, put the SES SMTP password in a new 640 file and point STISH_SMTP_PASS_FILE at it. Keep STISH_MAIL_FROM=noreply@stishsits.com once SES verifies the domain. No code change.

## 7. Google sign-in (web client turned on 1:30 AM CT Nov 22)
- Turn off: sed -i '/^STISH_GOOGLE_WEB_CLIENT_ID=/d' ~/private_html/stishsits-stripe.env   (button disappears; email codes and player codes keep working; accounts already linked to Google keep their SITS and can sign in by email code with the same address)
- Previous config: ~/private_html/backup-sales-20261122/google/stishsits-stripe.env.pre-google
- Google Cloud project `stishsits` (eric@armook.com) holds the OAuth clients; deleting clients there also stops it.
