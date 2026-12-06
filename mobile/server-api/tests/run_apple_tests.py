# Local tests for app/api/apple.php against a fake Apple PKI + mock App Store Server API / appleid.apple.com.
import json, os, subprocess, time, base64, hashlib, threading, shutil, datetime, urllib.request, urllib.parse, uuid, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa, padding
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature, encode_dss_signature

T = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(T)
STAGE = T + ("/uiroot" if os.environ.get("UI") == "1" else "/docroot")
BUNDLE = "com.armook.stishsits"
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def ub64u(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
now = datetime.datetime.now(datetime.timezone.utc)

def mk_cert(subject, issuer_name, pub, signer, ca, oid=None, days=3650):
    b = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, subject)]))
         .issuer_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, issuer_name)])).public_key(pub)
         .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
         .not_valid_after(now + datetime.timedelta(days=days))
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True))
    if oid: b = b.add_extension(x509.UnrecognizedExtension(x509.ObjectIdentifier(oid), b"\x05\x00"), critical=False)
    return b.sign(signer, hashes.SHA256())

def make_chain(leaf_oid="1.2.840.113635.100.6.11.1", mid_oid="1.2.840.113635.100.6.2.1"):
    rk = ec.generate_private_key(ec.SECP384R1()); mk = ec.generate_private_key(ec.SECP256R1()); lk = ec.generate_private_key(ec.SECP256R1())
    root = mk_cert("Test Root G3", "Test Root G3", rk.public_key(), rk, True)
    mid = mk_cert("Test WWDR", "Test Root G3", mk.public_key(), rk, True, mid_oid)
    leaf = mk_cert("Test StoreKit", "Test WWDR", lk.public_key(), mk, False, leaf_oid)
    return {"root": root, "mid": mid, "leaf": leaf, "lk": lk}

GOOD = make_chain(); EVIL = make_chain(); NOOID = make_chain(leaf_oid="1.2.3.4")
NOOID["root"] = GOOD["root"]  # same root name but a cert we didn't sign properly -> chain check must fail anyway

def jws(payload, chain=GOOD, x5c_root=None):
    der = lambda c: base64.b64encode(c.public_bytes(serialization.Encoding.DER)).decode()
    h = {"alg": "ES256", "x5c": [der(chain["leaf"]), der(chain["mid"]), der(x5c_root or chain["root"])]}
    inp = b64u(json.dumps(h).encode()) + "." + b64u(json.dumps(payload).encode())
    r, s = decode_dss_signature(chain["lk"].sign(inp.encode(), ec.ECDSA(hashes.SHA256())))
    return inp + "." + b64u(r.to_bytes(32, "big") + s.to_bytes(32, "big"))

def acct_token(acct):
    h = bytearray(hashlib.sha256(("stishsits-apple|" + acct).encode()).digest()[:16])
    h[6] = (h[6] & 0x0F) | 0x40; h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))

def tx(txid, acct, product="sits_300", env="Sandbox", **kw):
    ms = int(time.time() * 1000)
    d = {"transactionId": str(txid), "originalTransactionId": str(txid), "bundleId": BUNDLE, "productId": product, "type": "Consumable",
         "purchaseDate": ms, "signedDate": ms, "quantity": 1, "environment": env, "appAccountToken": acct_token(acct) if acct else None,
         "storefront": "USA", "price": 2990, "currency": "USD"}
    d.update(kw); return {k: v for k, v in d.items() if v is not None}

# ---- keys on disk ----
work = T + "/work"; shutil.rmtree(work, ignore_errors=True); os.makedirs(work + "/data"); os.makedirs(work + "/data-nokey")
open(work + "/root.pem", "wb").write(GOOD["root"].public_bytes(serialization.Encoding.PEM))
ROOT_SHA = hashlib.sha256(GOOD["root"].public_bytes(serialization.Encoding.DER)).hexdigest()
iap = ec.generate_private_key(ec.SECP256R1()); siwa = ec.generate_private_key(ec.SECP256R1())
pem = lambda k: k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
open(work + "/iap.p8", "wb").write(pem(iap)); open(work + "/siwa.p8", "wb").write(pem(siwa))
rsak = rsa.generate_private_key(public_exponent=65537, key_size=2048)
nums = rsak.public_key().public_numbers()
JWK = {"kty": "RSA", "kid": "TESTKID1", "use": "sig", "alg": "RS256", "n": b64u(nums.n.to_bytes(256, "big")), "e": b64u(nums.e.to_bytes(3, "big"))}

MOCK = {"txs": {}, "api_calls": 0, "jwt_ok": 0, "revoked": [], "token_calls": 0}
def es256_ok(jwt, pub):
    h, p, s = jwt.split("."); raw = ub64u(s)
    try:
        pub.verify(encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")), (h + "." + p).encode(), ec.ECDSA(hashes.SHA256())); return json.loads(ub64u(p))
    except Exception: return None
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/auth/keys": return self.send(200, {"keys": [JWK]})
        if "/inApps/v1/transactions/" in self.path:
            MOCK["api_calls"] += 1
            auth = self.headers.get("Authorization", "")[7:]
            c = es256_ok(auth, iap.public_key())
            if not c or c.get("aud") != "appstoreconnect-v1" or c.get("bid") != BUNDLE or c.get("iss") != "11111111-2222-3333-4444-555555555555": return self.send(401, {"errorCode": 4010000})
            MOCK["jwt_ok"] += 1
            tid = self.path.rsplit("/", 1)[1]
            t = MOCK["txs"].get(tid)
            if t is None: return self.send(404, {"errorCode": 4040010})
            return self.send(200, {"signedTransactionInfo": jws(t)})
        self.send(404, {})
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); body = urllib.parse.parse_qs(self.rfile.read(n).decode())
        sec = body.get("client_secret", [""])[0]; c = es256_ok(sec, siwa.public_key()) if sec else None
        ok = c and c.get("iss") == "FBHGHV44R4" and c.get("sub") == BUNDLE and c.get("aud") == "https://appleid.apple.com"
        if self.path == "/auth/token":
            MOCK["token_calls"] += 1
            return self.send(200, {"refresh_token": "rt-" + body["code"][0], "id_token": "x"}) if ok else self.send(400, {"error": "invalid_client"})
        if self.path == "/auth/revoke":
            if ok: MOCK["revoked"].append(body["token"][0]); return self.send(200, {})
            return self.send(400, {"error": "invalid_client"})
        self.send(404, {})
srv = ThreadingHTTPServer(("127.0.0.1", 8912), H); threading.Thread(target=srv.serve_forever, daemon=True).start()

base_env = (f"STISH_APPLE_ROOT_FILE={work}/root.pem\nSTISH_APPLE_ROOT_SHA256={ROOT_SHA}\nSTISH_APPLE_API_BASE=http://127.0.0.1:8912\n"
            f"STISH_APPLE_ID_BASE=http://127.0.0.1:8912\n")
open(work + "/env", "w").write(base_env + f"STISH_APPLE_KEY_ID=ABCDEFGHIJ\nSTISH_APPLE_ISSUER_ID=11111111-2222-3333-4444-555555555555\nSTISH_APPLE_KEY_FILE={work}/iap.p8\n"
                               f"STISH_APPLE_SIWA_KEY_ID=KLMNOPQRST\nSTISH_APPLE_SIWA_KEY_FILE={work}/siwa.p8\nSTISH_GOOGLE_IOS_CLIENT_ID=123-abc.apps.googleusercontent.com\n")
open(work + "/env-nokey", "w").write(base_env)
open(work + "/env-nosandbox", "w").write(open(work + "/env").read() + "STISH_APPLE_ALLOW_SANDBOX=off\n")
procs = []
def serve(port, env, data):
    e = dict(os.environ); e.update({"STISHSITS_DATA": data, "STISHSITS_STRIPE_ENV": env, "STISHSITS_APPLE_ENV": work + "/none.env", "PHP_CLI_SERVER_WORKERS": "6"})
    procs.append(subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", STAGE], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
serve(8911, work + "/env", work + "/data"); serve(8913, work + "/env-nokey", work + "/data-nokey"); serve(8914, work + "/env-nosandbox", work + "/data")
time.sleep(1.2)

def call(port, path, method="GET", body=None, auth=None, raw=None):
    url = f"http://127.0.0.1:{port}/app/api/index.php?r={path}"
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, method=method, data=data, headers={"Content-Type": "application/json", **({"X-Stish-Auth": auth} if auth else {})})
    try:
        r = urllib.request.urlopen(req); return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
def acct(port=8911):
    s, j = call(port, "/api/account", "POST", {}); assert s == 201, (s, j); return j["id"] + "." + j["token"], j["id"]
def points(a, port=8911): return call(port, "/api/me", auth=a)[1]["me"]["points"]
results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  -> {detail}"))
def notify(ntype, t, uid=None, chain=GOOD, bundle=BUNDLE):
    p = {"notificationType": ntype, "notificationUUID": uid or str(uuid.uuid4()), "signedDate": int(time.time() * 1000), "version": "2.0",
         "data": {"bundleId": bundle, "environment": t.get("environment", "Sandbox"), "signedTransactionInfo": jws(t, chain)}}
    return call(8911, "/api/apple/notify", "POST", {"signedPayload": jws(p, chain)})

def _idtok(sub, aud=BUNDLE, exp=None, email="relay@privaterelay.appleid.com", kid="TESTKID1"):
    h = {"alg": "RS256", "kid": kid}; nowt = int(time.time())
    c = {"iss": "https://appleid.apple.com", "aud": aud, "sub": sub, "iat": nowt, "exp": exp or nowt + 600, "email": email, "email_verified": "true"}
    inp = b64u(json.dumps(h).encode()) + "." + b64u(json.dumps(c).encode())
    return inp + "." + b64u(rsak.sign(inp.encode(), padding.PKCS1v15(), hashes.SHA256()))
idtok = _idtok

def server_tests():
    s, j = call(8911, "/api/health"); check("health still ok", s == 200 and j.get("ok"), j)
    s, j = call(8911, "/api/play/packs"); check("play packs route untouched", s == 200 and len(j["packs"]) == 3, j)
    s, j = call(8911, "/api/auth/config"); check("auth/config: apple on, googleIos id, google/email keys still present", s == 200 and j["apple"] is True and j["googleIos"] == "123-abc.apps.googleusercontent.com" and "google" in j and "email" in j, j)

    # inert without a key
    N, inn = acct(8913)
    s, j = call(8913, "/api/apple/packs", auth=N); check("no key: packs enabled=false, 3 packs", s == 200 and j["enabled"] is False and [p["productId"] for p in j["packs"]] == ["sits_300", "sits_600", "sits_1500"], j)
    s, j = call(8913, "/api/apple/verify", "POST", {"signedTransaction": jws(tx(9001, inn))}, N); check("no key: verify -> 503 retry, nothing credited", s == 503 and j.get("retry"), (s, j))

    A, ia = acct(); B, ib = acct()
    s, j = call(8911, "/api/apple/packs", auth=A); check("key: enabled, accountTag = derived UUID", s == 200 and j["enabled"] and j["accountTag"] == acct_token(ia), j)
    s, j = call(8911, "/api/apple/packs"); check("packs without auth: empty accountTag", j["accountTag"] == "", j)
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(tx(1, ia))}); check("verify without auth -> 401", s == 401, (s, j))
    start = points(A)
    t1 = tx(1000001, ia); MOCK["txs"]["1000001"] = t1
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t1)}, A)
    check("valid purchase -> credited +300, consumed:false (app finishes it)", s == 200 and j["status"] == "credited" and not j["duplicate"] and j["consumed"] is False and j["me"]["points"] == start + 300 and j["purchase"]["test"] is True, (s, j))
    check("App Store Server API called with a valid ES256 bearer token", MOCK["jwt_ok"] >= 1, MOCK)
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t1)}, A); check("same transaction again -> duplicate, no extra SITS", s == 200 and j["duplicate"] and j["me"]["points"] == start + 300, (s, j))
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t1)}, B); check("same transaction from another account -> 409", s == 409, (s, j))

    t2 = tx(1000002, ib); MOCK["txs"]["1000002"] = t2
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t2)}, A); check("appAccountToken of another account -> 403", s == 403, (s, j))
    good = jws(tx(1000003, ia)); h, p, sg = good.split("."); bad = h + "." + b64u(json.dumps(tx(1000003, ia, product="sits_1500")).encode()) + "." + sg
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": bad}, A); check("tampered payload -> 400", s == 400, (s, j))
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(tx(1000004, ia), EVIL)}, A); check("chain from a different root -> 400", s == 400, (s, j))
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(tx(1000004, ia), EVIL, x5c_root=GOOD["root"])}, A); check("forged chain claiming the real root -> 400", s == 400, (s, j))
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(tx(1000005, ia), NOOID)}, A); check("leaf without Apple OID -> 400", s == 400, (s, j))
    t = tx(1000006, ia, bundleId="com.other.app"); MOCK["txs"]["1000006"] = t
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t)}, A); check("other bundle id -> 400", s == 400, (s, j))
    t = tx(1000007, ia, env="Xcode"); s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t)}, A); check("Xcode environment -> 403", s == 403, (s, j))
    t = tx(1000008, ia, productId="sits_9999"); s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t)}, A); check("unknown product -> 400", s == 400, (s, j))
    t = tx(1000009, ia); s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t)}, A); check("Apple API doesn't know it (404) -> 400", s == 400, (s, j))
    t = tx(1000010, ia); MOCK["txs"]["1000010"] = dict(t, revocationDate=int(time.time() * 1000))
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t)}, A); check("Apple API says revoked -> 409", s == 409, (s, j))
    t = tx(1000011, ia); MOCK["txs"]["1000011"] = t
    s, j = call(8914, "/api/apple/verify", "POST", {"signedTransaction": jws(t)}, A); check("sandbox switched off -> 403", s == 403, (s, j))
    check("no SITS from any rejected attempt", points(A) == start + 300, points(A))

    t = tx(1000012, ia, product="sits_1500"); MOCK["txs"]["1000012"] = t
    out = []; ths = [threading.Thread(target=lambda: out.append(call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t)}, A))) for _ in range(6)]
    [x.start() for x in ths]; [x.join() for x in ths]
    check("6 parallel verifies of one transaction -> credited once (+1500)", points(A) == start + 1800 and all(x[0] == 200 for x in out), (points(A), [x[0] for x in out]))
    tp = tx(1000013, ia, product="sits_600", env="Production"); MOCK["txs"]["1000013"] = tp
    s, j = call(8911, "/api/apple/verify", "POST", {"purchaseToken": jws(tp)}, A); check("Production purchase (purchaseToken field) -> +600, test:false", s == 200 and j["me"]["points"] == start + 2400 and j["purchase"]["test"] is False, (s, j))

    # refunds via App Store Server Notifications v2
    u = str(uuid.uuid4())
    s, j = notify("REFUND", dict(t1, revocationDate=int(time.time() * 1000), revocationReason=0), u); check("REFUND notification -> 200 and 300 SITS taken back", s == 200 and points(A) == start + 2100, (s, j, points(A)))
    s, j = notify("REFUND", dict(t1, revocationDate=int(time.time() * 1000)), u); check("same notification again -> duplicate, nothing more taken", s == 200 and j.get("duplicate") and points(A) == start + 2100, (s, j))
    s, j = notify("REFUND", dict(t1, revocationDate=int(time.time() * 1000))); check("second REFUND for same transaction (new uuid) -> no double debit", s == 200 and points(A) == start + 2100, points(A))
    s, j = notify("REFUND_REVERSED", t1); check("REFUND_REVERSED -> SITS given back", s == 200 and points(A) == start + 2400, points(A))
    s, j = notify("REFUND", dict(t1, revocationDate=1), chain=EVIL); check("notification signed by another root -> 400, no change", s == 400 and points(A) == start + 2400, (s, points(A)))
    s, j = notify("REFUND", dict(t1, revocationDate=1), bundle="com.other.app"); check("notification for another app -> 200 ignored", s == 200 and points(A) == start + 2400, (s, points(A)))
    s, j = notify("TEST", t1); check("TEST notification -> 200", s == 200, (s, j))
    s, j = call(8911, "/api/apple/notify", "POST", raw=b"not json"); check("garbage notification -> 400", s == 400, (s, j))
    t3 = tx(1000014, ia); MOCK["txs"]["1000014"] = t3
    s, j = notify("REFUND", dict(t3, revocationDate=int(time.time() * 1000)))
    s, j = call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(t3)}, A); check("refunded before credit -> later verify 409 + finish", s == 409 and j.get("finish"), (s, j))
    # Spent SITS: refund can't push below 0
    C, ic = acct(); tc = tx(1000015, ic); MOCK["txs"]["1000015"] = tc
    call(8911, "/api/apple/verify", "POST", {"signedTransaction": jws(tc)}, C)
    acf = work + f"/data/accounts/{ic}.json"; a = json.load(open(acf)); a["points"] = 100; json.dump(a, open(acf, "w"))
    notify("REFUND", dict(tc, revocationDate=int(time.time() * 1000)))
    rec = json.load(open(work + "/data/apple-purchases/1000015.json"))
    check("refund after spending: balance floors at 0, shortfall recorded", points(C) == 0 and rec["refundShortfall"] == 200 and rec["refundTaken"] == 100, (points(C), rec))

    # Sign in with Apple
    def _unused(sub, aud=BUNDLE, exp=None, email="relay@privaterelay.appleid.com", kid="TESTKID1"):
        h = {"alg": "RS256", "kid": kid}; nowt = int(time.time())
        c = {"iss": "https://appleid.apple.com", "aud": aud, "sub": sub, "iat": nowt, "exp": exp or nowt + 600, "email": email, "email_verified": "true"}
        inp = b64u(json.dumps(h).encode()) + "." + b64u(json.dumps(c).encode())
        return inp + "." + b64u(rsak.sign(inp.encode(), padding.PKCS1v15(), hashes.SHA256()))
    D, idd = acct()
    s, j = call(8911, "/api/auth/apple", "POST", {"identityToken": idtok("001234.abcdef0123456789.0001"), "authorizationCode": "c1234567890abc", "givenName": "Rosie"}, D)
    check("Sign in with Apple -> signed in on this device's account, via apple", s == 200 and j["id"] == idd and j["me"]["signedIn"] and j["me"]["signInVia"] == "apple" and j["how"] == "this-device", (s, j))
    check("authorization code exchanged with SIWA client secret", MOCK["token_calls"] == 1 and json.load(open(work + f"/data/accounts/{idd}.json")).get("appleRefresh") == "rt-c1234567890abc", MOCK)
    E, ie = acct()
    s, j = call(8911, "/api/auth/apple", "POST", {"identityToken": idtok("001234.abcdef0123456789.0001")}, E); check("same Apple id on another device -> returning, same account", s == 200 and j["id"] == idd and j["how"] == "returning", (s, j))
    D2 = j["id"] + "." + j["token"]
    s, j = call(8911, "/api/auth/apple", "POST", {"identityToken": idtok("001234.x.0002", aud="com.other")}); check("wrong audience -> 401", s == 401, (s, j))
    s, j = call(8911, "/api/auth/apple", "POST", {"identityToken": idtok("001234.x.0003", exp=int(time.time()) - 3600)}); check("expired token -> 401", s == 401, (s, j))
    tk = idtok("001234.x.0004"); hh, pp, ss = tk.split("."); s, j = call(8911, "/api/auth/apple", "POST", {"identityToken": hh + "." + b64u(json.dumps({"iss": "https://appleid.apple.com", "aud": BUNDLE, "sub": "001234.x.9999", "iat": int(time.time()), "exp": int(time.time()) + 600}).encode()) + "." + ss})
    check("forged claims -> 401", s == 401, (s, j))

    # block a player (App Store 1.2)
    X, ix = acct(); Y, iy = acct(); Z, iz = acct()
    dbp = work + "/data/db.json"
    json.dump({"posts": [{"id": "bx", "userId": ix, "nick": "X", "secs": 5, "category": "x", "at": 2},
                         {"id": "by", "userId": iy, "nick": "Y", "secs": 5, "category": "x", "at": 1}],
               "comments": {"by": [{"id": "cx", "userId": ix, "nick": "X", "text": "hey", "at": 1}, {"id": "cy", "userId": iy, "nick": "Y", "text": "yo", "at": 1}]},
               "likes": {}, "reports": {}}, open(dbp, "w"))
    s, j = call(8911, "/api/blocks", "POST", {"postId": "bx"}, X); check("block yourself -> 400", s == 400, (s, j))
    s, j = call(8911, "/api/blocks", "POST", {"postId": "bx"}); check("block without auth -> 401", s == 401, (s, j))
    s, j = call(8911, "/api/blocks", "POST", {"postId": "nope"}, Z); check("block unknown post -> 404", s == 404, (s, j))
    s, j = call(8911, "/api/blocks", "POST", {"postId": "bx"}, Z); check("block X -> ok", s == 200 and j["blocked"] == 1, (s, j))
    s, j = call(8911, "/api/wall", auth=Z)
    check("Z's Wall hides X's post and X's comments", s == 200 and [p["id"] for p in j["posts"]] == ["by"] and [c["id"] for c in j["posts"][0]["comments"]] == ["cy"], j)
    s, j = call(8911, "/api/wall", auth=Y); check("others still see everything", [p["id"] for p in j["posts"]] == ["bx", "by"] and len(j["posts"][1]["comments"]) == 2, j)
    s, j = call(8911, "/api/wall"); check("signed-out Wall unchanged", [p["id"] for p in j["posts"]] == ["bx", "by"], j)
    s, j = call(8911, "/api/blocks/clear", "POST", {}, Z); s, j = call(8911, "/api/wall", auth=Z); check("unblock everyone -> X visible again", [p["id"] for p in j["posts"]] == ["bx", "by"], j)

    # account deletion
    db = work + "/data/db.json"; os.makedirs(work + "/data/clips", exist_ok=True)
    open(work + "/data/clips/p1.webm", "wb").write(b"x"); open(work + "/data/clips/p2.webm", "wb").write(b"x")
    json.dump({"posts": [{"id": "p1", "userId": idd, "nick": "R", "secs": 5, "category": "x", "at": 1, "clip": "p1.webm"},
                         {"id": "p2", "userId": ia, "nick": "A", "secs": 5, "category": "x", "at": 1, "clip": "p2.webm"}],
               "comments": {"p2": [{"id": "c1", "userId": idd, "nick": "R", "text": "hi", "at": 1}, {"id": "c2", "userId": ia, "nick": "A", "text": "yo", "at": 1}]},
               "likes": {"p2": [idd, ia]}, "reports": {}}, open(db, "w"))
    s, j = call(8911, "/api/me/delete", "POST", {}, D2); check("delete without confirm -> 400", s == 400, (s, j))
    s, j = call(8911, "/api/me/delete", "POST", {"confirm": "DELETE"}); check("delete without auth -> 401", s == 401, (s, j))
    s, j = call(8911, "/api/me/delete", "POST", {"confirm": "DELETE"}, D2)
    d = json.load(open(db))
    check("delete -> account file, posts, clip, comments and likes gone; other player's post kept",
          s == 200 and not os.path.exists(work + f"/data/accounts/{idd}.json") and [p["id"] for p in d["posts"]] == ["p2"] and not os.path.exists(work + "/data/clips/p1.webm")
          and os.path.exists(work + "/data/clips/p2.webm") and [c["id"] for c in d["comments"]["p2"]] == ["c2"] and d["likes"]["p2"] == [ia], (s, j, d))
    check("delete -> Sign in with Apple token revoked", MOCK["revoked"] == ["rt-c1234567890abc"], MOCK["revoked"])
    s, j = call(8911, "/api/me", auth=D2); check("deleted account's token no longer works", s in (401, 404) or not j.get("me", {}).get("signedIn"), (s, j))
    s, j = call(8911, "/api/auth/apple", "POST", {"identityToken": idtok("001234.abcdef0123456789.0001")})
    check("same Apple id after delete -> brand-new account", s == 200 and j["id"] != idd and j["how"] == "new", (s, j))
try:
    if os.environ.get("UI") == "1":
        import ui_apple; ui_apple.run(globals())
    else:
        server_tests()
finally:
    for p in procs: p.terminate()
    srv.shutdown()
fails = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(fails)}/{len(results)} passed")
sys.exit(1 if fails else 0)
