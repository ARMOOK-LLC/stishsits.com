# StishSits SITS packs (live since Nov 22, 2026 ~1:10 AM CT)
Packs: 100 SITS $0.99 · 600 SITS $4.99 · 1,500 SITS $9.99 (one-time, USD, Stripe hosted Checkout, ARMOOK acct, card descriptor suffix STISHSITS)
Live: prod_VfqVslMSsorKIL/price_1UeUo7PimN16GEQnhZ2XbnHB · prod_VfqVfvi6kl62A5/price_1UeUo9PimN16GEQnO61pn1F4 · prod_VfqV8TG9MDMp02/price_1UeUoAPimN16GEQnhGZvQPts · webhook we_1UeUoQPimN16GEQnX8zfGsjs
Test: prod_Vfpv58slfiDRsv/price_1UeUFgPimN16GEQnKN3kpVHe · prod_VfpvzNrLWKYOAe/price_1UeUFiPimN16GEQnJSHBUgTC · prod_VfpvWjUEdAg78e/price_1UeUFkPimN16GEQnlroIhSKO · webhook we_1UeULsPimN16GEQnjplon3k5
Webhook URL: https://stishsits.com/app/api/stripe-webhook.php (completed, async_payment_succeeded, async_payment_failed)
Code: public_html/app/api/sales.php (accounts, packs, checkout, webhook, sign-in, song hooks); front end app-0.2.0.js / store-0.2.0.js / sit-engine-0.2.0.js. New code must import store-0.2.0.js, not store.js.
Data (~/private_html/stishsits-app-data): accounts/<id>.json, purchases/<cs_id>.json, purchases.jsonl, sales-log.jsonl, migrations.json, google-index.json, email-index.json, email-codes.json, ratelimit.json
Song hooks (in sales.php): stish_current_user_id(), stish_sits_balance($uid), stish_spend_sits($uid,$amount,"song:<id>") — idempotent per reason.
Config: ~/private_html/stishsits-stripe.env (secret). Optional: STISH_GOOGLE_WEB_CLIENT_ID, STISH_EMAIL_LOGIN=on + STISH_SMTP_*.
Email codes: Brevo SMTP smtp-relay.brevo.com:587, From noreply@stishsits.com, key file ~/private_html/stishsits-brevo.key, swappable via STISH_SMTP_* / STISH_SMTP_PASS_FILE.
