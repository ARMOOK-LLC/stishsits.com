<?php
// StishSits on iPhone: App Store in-app purchases for SITS packs, App Store Server Notifications v2
// (refunds), Sign in with Apple (and revoking it when a player deletes their account).
//
// Purchases: the app sends Apple's signed JWS transaction to POST /api/apple/verify. The server checks the
// x5c chain up to the pinned Apple Root CA - G3, the ES256 signature, bundle id, product, appAccountToken
// (derived from the player account) and environment, then re-reads the transaction from the App Store
// Server API, credits SITS once (idempotent by transactionId) and tells the app to finish the transaction.
//
// Everything that needs a key stays off until the key exists (see appleSalesEnabled()).
// Config lives outside the web root: ~/private_html/stishsits-apple.env (optional; read after
// stishsits-stripe.env, same KEY=value format). Key files: ~/private_html/stishsits-apple.p8 (In-App
// Purchase key) and ~/private_html/stishsits-apple-siwa.p8 (Sign in with Apple key, for token revoke).
//   STISH_APPLE_KEY_ID, STISH_APPLE_ISSUER_ID       In-App Purchase key id + App Store Connect issuer id
//   STISH_APPLE_KEY_FILE                             default ~/private_html/stishsits-apple.p8
//   STISH_APPLE_APP_ID                               numeric Apple ID of the app (optional extra check)
//   STISH_APPLE_SALES=off                            pause iPhone packs
//   STISH_APPLE_ALLOW_SANDBOX=off                    stop crediting Sandbox/TestFlight purchases (keep ON
//                                                    while App Review tests: reviewers buy in Sandbox)
//   STISH_APPLE_SIGNIN=off                           hide Sign in with Apple
//   STISH_APPLE_SIWA_KEY_ID, STISH_APPLE_SIWA_KEY_FILE   Sign in with Apple key (token exchange + revoke)
//   STISH_APPLE_TEAM_ID                              default FBHGHV44R4
//   STISH_GOOGLE_IOS_CLIENT_ID                       iOS OAuth client (also add it to STISH_GOOGLE_EXTRA_AUDIENCES)
// Tests only: STISH_APPLE_ROOT_FILE, STISH_APPLE_ROOT_SHA256, STISH_APPLE_API_BASE, STISH_APPLE_ID_BASE.
declare(strict_types=1);
if (!defined("STISH_API")) { http_response_code(404); exit; }

const APPLE_BUNDLE_ID = "com.armook.stishsits";
const APPLE_TEAM_DEFAULT = "FBHGHV44R4";
const APPLE_VERIFY_PER_ACCOUNT_HOUR = 40;
const APPLE_ROOT_G3_SHA256 = "63343abfb89a6a03ebb57e9b3f5fa7be7c4f5c756f3017b3a8c488c3653e9179";
const APPLE_ROOT_G3_PEM = <<<'PEM'
-----BEGIN CERTIFICATE-----
MIICQzCCAcmgAwIBAgIILcX8iNLFS5UwCgYIKoZIzj0EAwMwZzEbMBkGA1UEAwwS
QXBwbGUgUm9vdCBDQSAtIEczMSYwJAYDVQQLDB1BcHBsZSBDZXJ0aWZpY2F0aW9u
IEF1dGhvcml0eTETMBEGA1UECgwKQXBwbGUgSW5jLjELMAkGA1UEBhMCVVMwHhcN
MTQwNDMwMTgxOTA2WhcNMzkwNDMwMTgxOTA2WjBnMRswGQYDVQQDDBJBcHBsZSBS
b290IENBIC0gRzMxJjAkBgNVBAsMHUFwcGxlIENlcnRpZmljYXRpb24gQXV0aG9y
aXR5MRMwEQYDVQQKDApBcHBsZSBJbmMuMQswCQYDVQQGEwJVUzB2MBAGByqGSM49
AgEGBSuBBAAiA2IABJjpLz1AcqTtkyJygRMc3RCV8cWjTnHcFBbZDuWmBSp3ZHtf
TjjTuxxEtX/1H7YyYl3J6YRbTzBPEVoA/VhYDKX1DyxNB0cTddqXl5dvMVztK517
IDvYuVTZXpmkOlEKMaNCMEAwHQYDVR0OBBYEFLuw3qFYM4iapIqZ3r6966/ayySr
MA8GA1UdEwEB/wQFMAMBAf8wDgYDVR0PAQH/BAQDAgEGMAoGCCqGSM49BAMDA2gA
MGUCMQCD6cHEFl4aXTQY2e3v9GwOAEZLuN+yRhHFD/3meoyhpmvOwgPUnPWTxnS4
at+qIxUCMG1mihDK1A3UT82NQz60imOlM27jbdoXt2QfyFMm+YhidDkLF1vLUagM
6BgD56KyKA==
-----END CERTIFICATE-----
PEM;
const APPLE_OID_LEAF = "1.2.840.113635.100.6.11.1";
const APPLE_OID_INTERMEDIATE = "1.2.840.113635.100.6.2.1";

// ---------- config ----------
function appleEnv(): array {
    static $env = null;
    if ($env !== null) return $env;
    $env = stishEnv();
    $f = getenv("STISHSITS_APPLE_ENV") ?: dirname(dataDir()) . "/stishsits-apple.env";
    if (is_readable($f)) {
        foreach (file($f, FILE_IGNORE_NEW_LINES) ?: [] as $line) {
            $line = trim($line);
            if ($line === "" || $line[0] === "#" || !str_contains($line, "=")) continue;
            [$k, $v] = explode("=", $line, 2);
            $env[trim($k)] = trim(trim($v), "\"'");
        }
    }
    return $env;
}
function appleCfg(string $k, string $def = ""): string { $v = trim((string)(appleEnv()[$k] ?? "")); return $v !== "" ? $v : $def; }
function appleOn(string $k, bool $def = true): bool { $v = strtolower(appleCfg($k, $def ? "on" : "off")); return !in_array($v, ["off", "0", "false", "no"], true); }
function applePrivate(): string { return dirname(dataDir()); }
function appleTeamId(): string { return appleCfg("STISH_APPLE_TEAM_ID", APPLE_TEAM_DEFAULT); }
function appleKeyPem(string $fileKey, string $defName): ?string {
    $f = appleCfg($fileKey, applePrivate() . "/" . $defName);
    if ($f !== "" && $f[0] !== "/") $f = applePrivate() . "/" . $f;
    if (!is_readable($f)) return null;
    $pem = (string)file_get_contents($f);
    return str_contains($pem, "PRIVATE KEY") ? $pem : null;
}
function appleIapKey(): ?array {
    $kid = appleCfg("STISH_APPLE_KEY_ID"); $iss = appleCfg("STISH_APPLE_ISSUER_ID");
    if (!preg_match('/^[A-Z0-9]{10}$/', $kid) || !preg_match('/^[0-9a-f-]{36}$/i', $iss)) return null;
    $pem = appleKeyPem("STISH_APPLE_KEY_FILE", "stishsits-apple.p8");
    return $pem ? ["kid" => $kid, "iss" => $iss, "pem" => $pem] : null;
}
function appleSiwaKey(): ?array {
    $kid = appleCfg("STISH_APPLE_SIWA_KEY_ID");
    if (!preg_match('/^[A-Z0-9]{10}$/', $kid)) return null;
    $pem = appleKeyPem("STISH_APPLE_SIWA_KEY_FILE", "stishsits-apple-siwa.p8");
    return $pem ? ["kid" => $kid, "pem" => $pem] : null;
}
function appleSalesEnabled(): bool { return appleOn("STISH_APPLE_SALES") && appleIapKey() !== null; }
function appleAllowSandbox(): bool { return appleOn("STISH_APPLE_ALLOW_SANDBOX"); }
function appleSignInOn(): bool { return appleOn("STISH_APPLE_SIGNIN"); }
function googleIosClientId(): string {
    $id = appleCfg("STISH_GOOGLE_IOS_CLIENT_ID");
    return preg_match('/^[0-9]+-[a-z0-9]+\.apps\.googleusercontent\.com$/', $id) ? $id : "";
}
function appleApiBase(string $env): string {
    $b = appleCfg("STISH_APPLE_API_BASE");
    if ($b !== "") return rtrim($b, "/") . ($env === "Sandbox" ? "/sandbox" : "/production");
    return $env === "Sandbox" ? "https://api.storekit-sandbox.itunes.apple.com" : "https://api.storekit.itunes.apple.com";
}
function appleIdBase(): string { return rtrim(appleCfg("STISH_APPLE_ID_BASE", "https://appleid.apple.com"), "/"); }

// Packs are the same product ids, SITS and prices as Google Play (play.php).
function applePacks(): array { return playPacks(); }

// appAccountToken: a UUID derived from the player account, set at purchase time and checked on verify.
function appleAccountToken(string $acct): string {
    $h = substr(hash("sha256", "stishsits-apple|" . $acct, true), 0, 16);
    $h[6] = chr((ord($h[6]) & 0x0f) | 0x40);
    $h[8] = chr((ord($h[8]) & 0x3f) | 0x80);
    $x = bin2hex($h);
    return substr($x, 0, 8) . "-" . substr($x, 8, 4) . "-" . substr($x, 12, 4) . "-" . substr($x, 16, 4) . "-" . substr($x, 20);
}

// ---------- JWS / JWT helpers ----------
function appleB64u(string $s): string { return rtrim(strtr(base64_encode($s), "+/", "-_"), "="); }
function appleUnB64u(string $s): string { return (string)base64_decode(strtr($s, "-_", "+/") . str_repeat("=", (4 - strlen($s) % 4) % 4)); }
function appleDerPem(string $der): string { return "-----BEGIN CERTIFICATE-----\n" . chunk_split(base64_encode($der), 64, "\n") . "-----END CERTIFICATE-----\n"; }
function appleRootPem(): string { $f = appleCfg("STISH_APPLE_ROOT_FILE"); return $f !== "" && is_readable($f) ? (string)file_get_contents($f) : APPLE_ROOT_G3_PEM; }
function appleRootSha256(): string { return strtolower(appleCfg("STISH_APPLE_ROOT_SHA256", APPLE_ROOT_G3_SHA256)); }

function appleRawToDer(string $raw): ?string {
    if (strlen($raw) !== 64) return null;
    $int = function (string $x): string {
        $x = ltrim($x, "\x00");
        if ($x === "") $x = "\x00";
        if (ord($x[0]) > 0x7f) $x = "\x00" . $x;
        return "\x02" . chr(strlen($x)) . $x;
    };
    $seq = $int(substr($raw, 0, 32)) . $int(substr($raw, 32, 32));
    return "\x30" . chr(strlen($seq)) . $seq;
}
function appleDerToRaw(string $der): ?string {
    // SEQUENCE { INTEGER r, INTEGER s } -> 32-byte r || 32-byte s
    if (strlen($der) < 8 || $der[0] !== "\x30") return null;
    $p = 2;
    if (ord($der[1]) & 0x80) $p = 2 + (ord($der[1]) & 0x7f);
    $out = "";
    for ($i = 0; $i < 2; $i++) {
        if (($der[$p] ?? "") !== "\x02") return null;
        $len = ord($der[$p + 1]);
        $v = ltrim(substr($der, $p + 2, $len), "\x00");
        if (strlen($v) > 32) return null;
        $out .= str_pad($v, 32, "\x00", STR_PAD_LEFT);
        $p += 2 + $len;
    }
    return $out;
}
/** ES256 JWT signed with an Apple .p8 key (App Store Server API bearer token, Sign in with Apple client secret). */
function appleEs256Jwt(array $header, array $claims, string $pem): ?string {
    $input = appleB64u(json_encode($header, JSON_UNESCAPED_SLASHES)) . "." . appleB64u(json_encode($claims, JSON_UNESCAPED_SLASHES));
    $key = openssl_pkey_get_private($pem);
    if ($key === false) return null;
    $der = "";
    if (!openssl_sign($input, $der, $key, OPENSSL_ALGO_SHA256)) return null;
    $raw = appleDerToRaw($der);
    return $raw ? $input . "." . appleB64u($raw) : null;
}

/**
 * Verifies an App Store signed JWS (transaction, renewal info or notification payload).
 * Returns the decoded payload, or null if anything about the chain or signature is off.
 */
function appleVerifyJws(string $jws): ?array {
    if (strlen($jws) > 60000) return null;
    $parts = explode(".", $jws);
    if (count($parts) !== 3) return null;
    $h = json_decode(appleUnB64u($parts[0]), true);
    $payload = json_decode(appleUnB64u($parts[1]), true);
    if (!is_array($h) || !is_array($payload) || ($h["alg"] ?? "") !== "ES256") return null;
    $x5c = $h["x5c"] ?? null;
    if (!is_array($x5c) || count($x5c) < 3) return null;
    $ders = [];
    foreach (array_slice($x5c, 0, 3) as $c) { $d = base64_decode((string)$c, true); if ($d === false || $d === "") return null; $ders[] = $d; }
    // The chain must end at the pinned Apple root (compare the exact certificate, not just a name).
    if (!hash_equals(appleRootSha256(), hash("sha256", $ders[2]))) return null;
    $rootPem = appleRootPem();
    $rootDer = base64_decode(preg_replace('/-----[^-]+-----|\s+/', "", $rootPem) ?? "", true);
    if (!is_string($rootDer) || !hash_equals(hash("sha256", $rootDer), hash("sha256", $ders[2]))) return null;
    [$leafPem, $midPem] = [appleDerPem($ders[0]), appleDerPem($ders[1])];
    if (@openssl_x509_verify($midPem, $rootPem) !== 1) return null;
    if (@openssl_x509_verify($leafPem, $midPem) !== 1) return null;
    $leaf = openssl_x509_parse($leafPem); $mid = openssl_x509_parse($midPem);
    if (!is_array($leaf) || !is_array($mid)) return null;
    if (!array_key_exists(APPLE_OID_LEAF, (array)($leaf["extensions"] ?? []))) return null;
    if (!array_key_exists(APPLE_OID_INTERMEDIATE, (array)($mid["extensions"] ?? []))) return null;
    // Check validity at the time Apple signed it (older unfinished transactions stay valid after a cert rotation).
    $signedAt = isset($payload["signedDate"]) ? intdiv((int)$payload["signedDate"], 1000) : time();
    if ($signedAt > time() + 300) return null;
    foreach ([$leaf, $mid] as $c) {
        if ($signedAt < (int)($c["validFrom_time_t"] ?? PHP_INT_MAX) || $signedAt > (int)($c["validTo_time_t"] ?? 0)) return null;
    }
    $der = appleRawToDer(appleUnB64u($parts[2]));
    $pub = openssl_pkey_get_public($leafPem);
    if (!$der || $pub === false) return null;
    if (openssl_verify($parts[0] . "." . $parts[1], $der, $pub, OPENSSL_ALGO_SHA256) !== 1) return null;
    return $payload;
}

function appleHttp(string $method, string $url, array $headers, string $body = ""): array {
    $ch = curl_init($url);
    curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_CUSTOMREQUEST => $method, CURLOPT_TIMEOUT => 20, CURLOPT_HTTPHEADER => $headers]);
    if ($method !== "GET") curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
    $raw = curl_exec($ch);
    $code = (int)curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
    $err = curl_error($ch);
    curl_close($ch);
    $j = is_string($raw) && $raw !== "" ? json_decode($raw, true) : [];
    return ["code" => $code, "json" => is_array($j) ? $j : [], "err" => $err];
}

/** App Store Server API: Get Transaction Info. Returns ["code"=>int, "tx"=>?array]. */
function appleGetTransaction(string $txId, string $env): array {
    $k = appleIapKey();
    if (!$k) return ["code" => 0, "tx" => null];
    $now = time();
    $jwt = appleEs256Jwt(["alg" => "ES256", "kid" => $k["kid"], "typ" => "JWT"],
        ["iss" => $k["iss"], "iat" => $now, "exp" => $now + 1200, "aud" => "appstoreconnect-v1", "bid" => APPLE_BUNDLE_ID], $k["pem"]);
    if (!$jwt) { salesLog("apple_sign_fail"); return ["code" => 0, "tx" => null]; }
    $r = appleHttp("GET", appleApiBase($env) . "/inApps/v1/transactions/" . rawurlencode($txId), ["Authorization: Bearer $jwt"]);
    $tx = null;
    if ($r["code"] === 200) $tx = appleVerifyJws((string)($r["json"]["signedTransactionInfo"] ?? ""));
    return ["code" => $r["code"], "tx" => $tx];
}

// ---------- purchase records ----------
function appleRecordFile(string $txId): string { return dataDir() . "/apple-purchases/" . $txId . ".json"; }
function appleRecord(string $txId): ?array {
    $f = appleRecordFile($txId);
    if (!is_file($f)) return null;
    $r = json_decode((string)file_get_contents($f), true);
    return is_array($r) ? $r : null;
}
function applePublicPurchase(array $rec): array {
    return ["productId" => $rec["productId"], "sits" => $rec["sits"], "at" => $rec["at"],
        "orderRef" => substr((string)$rec["transactionId"], -12), "test" => !empty($rec["test"])];
}
function appleWriteRecord(string $txId, array $rec): void {
    $old = umask(0007);
    $dir = dirname(appleRecordFile($txId));
    if (!is_dir($dir)) @mkdir($dir, 0770, true);
    $ok = file_put_contents(appleRecordFile($txId), json_encode($rec, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES), LOCK_EX);
    umask($old);
    if ($ok === false) throw new RuntimeException("Could not persist apple purchase");
}

/** Checks a verified transaction payload against what we sell. Returns an error [code, message] or null. */
function appleCheckTx(array $tx, ?string $acct): ?array {
    if (($tx["bundleId"] ?? "") !== APPLE_BUNDLE_ID) return [400, "That purchase is for a different app."];
    $appId = appleCfg("STISH_APPLE_APP_ID");
    if ($appId !== "" && isset($tx["appAppleId"]) && (string)$tx["appAppleId"] !== $appId) return [400, "That purchase is for a different app."];
    if (!isset(applePacks()[(string)($tx["productId"] ?? "")])) return [400, "Unknown SITS pack."];
    if (($tx["type"] ?? "") !== "Consumable") return [400, "Unknown SITS pack."];
    if (!preg_match('/^[0-9]{1,30}$/', (string)($tx["transactionId"] ?? ""))) return [400, "Bad purchase."];
    $env = (string)($tx["environment"] ?? "");
    if ($env !== "Production" && $env !== "Sandbox") return [403, "That purchase came from a test build that can't add SITS."];
    if ($env === "Sandbox" && !appleAllowSandbox()) return [403, "Test purchases are switched off."];
    if (!empty($tx["revocationDate"])) return [409, "That purchase was refunded or canceled."];
    if ($acct !== null) {
        $tok = strtolower((string)($tx["appAccountToken"] ?? ""));
        if (!hash_equals(appleAccountToken($acct), $tok)) return [403, "That purchase was made on a different player account."];
    }
    return null;
}

function appleVerifyRoute(): void {
    $id = requireAuth();
    $body = readJson();
    $jws = (string)($body["signedTransaction"] ?? $body["purchaseToken"] ?? "");
    if ($jws === "" || strlen($jws) > 60000) respond(400, ["error" => "Bad purchase."]);
    $tx = appleVerifyJws($jws);
    if (!$tx) { salesLog("apple_verify_bad_jws", ["account" => $id]); respond(400, ["error" => "The App Store didn't sign that purchase."]); }
    $txId = (string)($tx["transactionId"] ?? "");
    if (!preg_match('/^[0-9]{1,30}$/', $txId)) respond(400, ["error" => "Bad purchase."]);

    // Already handled? Same answer every time, no extra SITS.
    $rec = appleRecord($txId);
    if ($rec) {
        if (($rec["account"] ?? "") !== $id && !empty($rec["credited"])) { salesLog("apple_tx_other_account", ["tx" => substr($txId, -8), "account" => $id]); respond(409, ["error" => "That purchase belongs to another player account."]); }
        if (!empty($rec["refunded"])) respond(409, ["error" => "That purchase was refunded.", "finish" => true]);
        if (!empty($rec["credited"])) {
            $me = updateAccount($id, fn(&$a) => publicMe($a));
            respond(200, ["status" => "credited", "duplicate" => true, "consumed" => false, "purchase" => applePublicPurchase($rec), "me" => $me]);
        }
    }

    if (!appleSalesEnabled()) respond(503, ["error" => "SITS packs are paused right now. Your App Store purchase is safe and will be added the next time you open the app.", "retry" => true]);
    if (!rateHit("asv:" . $id, APPLE_VERIFY_PER_ACCOUNT_HOUR, 3600)) respond(429, ["error" => "Too many tries in a row. Please wait a bit."]);
    $bad = appleCheckTx($tx, $id);
    if ($bad) { salesLog("apple_verify_rejected", ["account" => $id, "code" => $bad[0], "why" => $bad[1]]); respond($bad[0], ["error" => $bad[1]]); }

    // Ask Apple for the current state of this transaction (catches refunds and anything replayed).
    $env = (string)$tx["environment"];
    $g = appleGetTransaction($txId, $env);
    if ($g["code"] === 404 || $g["code"] === 400) { salesLog("apple_verify_unknown", ["code" => $g["code"], "account" => $id]); respond(400, ["error" => "The App Store didn't recognize that purchase."]); }
    if ($g["code"] !== 200 || !$g["tx"]) { salesLog("apple_verify_unreachable", ["code" => $g["code"], "account" => $id]); respond(502, ["error" => "Couldn't reach the App Store to confirm. Your purchase is safe; it will be added the next time you open the app.", "retry" => true]); }
    $live = $g["tx"];
    if ((string)($live["transactionId"] ?? "") !== $txId || ($live["productId"] ?? "") !== ($tx["productId"] ?? "")) respond(400, ["error" => "Pack mismatch."]);
    $bad = appleCheckTx($live, $id);
    if ($bad) { salesLog("apple_verify_rejected_live", ["account" => $id, "code" => $bad[0], "why" => $bad[1]]); respond($bad[0], ["error" => $bad[1]]); }

    $productId = (string)$live["productId"];
    $qty = max(1, min(10, (int)($live["quantity"] ?? 1)));
    $sits = applePacks()[$productId]["sits"] * $qty;
    $isTest = $env === "Sandbox";
    $result = lockedJson(dataDir() . "/apple-purchases/.lock.json", function (&$lock) use ($txId, $id, $productId, $sits, $qty, $isTest, $live) {
        $existing = appleRecord($txId);
        if ($existing && (!empty($existing["credited"]) || !empty($existing["refunded"]))) return !empty($existing["refunded"]) ? "refunded" : "duplicate";
        $balance = updateAccount($id, function (&$a) use ($txId, $sits) {
            $mark = "as:" . $txId;
            // Marker and balance change share one account lock, so a retry can never double-credit.
            if (isset($a["purchaseCredits"][$mark])) return (int)$a["purchaseCredits"][$mark];
            $a["points"] += $sits;
            $a["bought"] = (int)($a["bought"] ?? 0) + $sits;
            $a["purchaseCredits"][$mark] = (int)$a["points"];
            $a["purchases"] = array_slice(array_merge((array)($a["purchases"] ?? []), [$mark]), -100);
            return (int)$a["points"];
        });
        $rec = [
            "transactionId" => $txId, "originalTransactionId" => (string)($live["originalTransactionId"] ?? $txId),
            "account" => $id, "productId" => $productId, "sits" => $sits, "quantity" => $qty, "test" => $isTest,
            "environment" => (string)($live["environment"] ?? ""), "storefront" => (string)($live["storefront"] ?? ""),
            "price" => $live["price"] ?? null, "currency" => (string)($live["currency"] ?? ""),
            "purchaseDate" => (string)($live["purchaseDate"] ?? ""), "at" => gmdate("c"), "balanceAfter" => $balance,
            "credited" => true, "refunded" => false, "via" => "apple-verify",
        ];
        appleWriteRecord($txId, $rec);
        @file_put_contents(dataDir() . "/apple-purchases.jsonl", json_encode($rec, JSON_UNESCAPED_SLASHES) . "\n", FILE_APPEND | LOCK_EX);
        $lock = ["last" => substr($txId, -8), "at" => gmdate("c")];
        return "credited";
    });
    salesLog("apple_fulfill", ["account" => $id, "product" => $productId, "result" => $result, "test" => $isTest, "tx" => substr($txId, -8)]);
    if ($result === "refunded") respond(409, ["error" => "That purchase was refunded.", "finish" => true]);
    $rec = appleRecord($txId) ?: [];
    $me = updateAccount($id, fn(&$a) => publicMe($a));
    respond(200, ["status" => "credited", "duplicate" => $result === "duplicate", "consumed" => false, "purchase" => applePublicPurchase($rec), "me" => $me]);
}

// ---------- App Store Server Notifications v2 ----------
function appleAdjustForRefund(string $txId, bool $refund, string $reason, array $tx): string {
    return lockedJson(dataDir() . "/apple-purchases/.lock.json", function (&$lock) use ($txId, $refund, $reason, $tx) {
        $rec = appleRecord($txId);
        if (!$rec) {
            if (!$refund) return "unknown";
            // Refunded before we ever credited it: remember, so a later verify can't add SITS.
            appleWriteRecord($txId, ["transactionId" => $txId, "account" => "", "productId" => (string)($tx["productId"] ?? ""), "sits" => 0,
                "credited" => false, "refunded" => true, "refundedAt" => gmdate("c"), "refundReason" => $reason, "at" => gmdate("c"), "test" => ($tx["environment"] ?? "") === "Sandbox"]);
            return "refunded-before-credit";
        }
        if ($refund && !empty($rec["refunded"])) return "already-refunded";
        if (!$refund && empty($rec["refunded"])) return "not-refunded";
        $acct = (string)($rec["account"] ?? "");
        $sits = (int)($rec["sits"] ?? 0);
        $taken = 0;
        if (!empty($rec["credited"]) && validAcctId($acct) && is_file(acctFile($acct)) && $sits > 0) {
            $taken = (int)updateAccount($acct, function (&$a) use ($refund, $sits, $txId) {
                $mark = "asr:" . $txId;
                if ($refund) {
                    if (isset($a["refundDebits"][$mark])) return (int)$a["refundDebits"][$mark];
                    $take = min($sits, max(0, (int)$a["points"]));
                    $a["points"] = (int)$a["points"] - $take;
                    $a["bought"] = max(0, (int)($a["bought"] ?? 0) - $sits);
                    $a["refundDebits"][$mark] = $take;
                    return $take;
                }
                $was = (int)($a["refundDebits"][$mark] ?? 0);
                unset($a["refundDebits"][$mark]);
                $a["points"] = (int)$a["points"] + $was;
                $a["bought"] = (int)($a["bought"] ?? 0) + $sits;
                return $was;
            });
        }
        $rec["refunded"] = $refund;
        if ($refund) { $rec["refundedAt"] = gmdate("c"); $rec["refundReason"] = $reason; $rec["refundTaken"] = $taken; $rec["refundShortfall"] = max(0, $sits - $taken); }
        else { $rec["refundReversedAt"] = gmdate("c"); }
        appleWriteRecord($txId, $rec);
        return $refund ? "refunded" : "reversed";
    });
}

function appleNotifyRoute(): void {
    $raw = (string)file_get_contents("php://input");
    if (strlen($raw) > 200000) respond(413, ["error" => "too big"]);
    $body = json_decode($raw, true);
    $n = is_array($body) ? appleVerifyJws((string)($body["signedPayload"] ?? "")) : null;
    if (!$n) { salesLog("apple_notify_bad"); respond(400, ["error" => "bad signature"]); }
    $type = (string)($n["notificationType"] ?? "");
    $sub = (string)($n["subtype"] ?? "");
    $uuid = (string)($n["notificationUUID"] ?? "");
    $data = is_array($n["data"] ?? null) ? $n["data"] : [];
    if (!preg_match('/^[0-9a-fA-F-]{36}$/', $uuid)) respond(400, ["error" => "bad notification"]);
    if (($data["bundleId"] ?? "") !== APPLE_BUNDLE_ID) { salesLog("apple_notify_other_app", ["type" => $type]); respond(200, ["ok" => true]); }
    $seen = dataDir() . "/apple-notifications/" . strtolower($uuid) . ".json";
    if (is_file($seen)) respond(200, ["ok" => true, "duplicate" => true]);

    $result = "logged";
    $tx = null;
    if (!empty($data["signedTransactionInfo"])) $tx = appleVerifyJws((string)$data["signedTransactionInfo"]);
    $txId = is_array($tx) ? (string)($tx["transactionId"] ?? "") : "";
    if (in_array($type, ["REFUND", "REFUND_REVERSED", "REVOKE"], true)) {
        if (!$tx || !preg_match('/^[0-9]{1,30}$/', $txId) || ($tx["bundleId"] ?? "") !== APPLE_BUNDLE_ID) respond(400, ["error" => "bad transaction"]);
        $reason = (string)($tx["revocationReason"] ?? $sub);
        $result = appleAdjustForRefund($txId, $type !== "REFUND_REVERSED", $reason, $tx);
    } elseif ($type === "CONSUMPTION_REQUEST") {
        // Apple asks for consumption info when a customer requests a refund. Sending it is optional and needs the
        // customer's consent flag; we only record it. Apple decides the refund either way.
        $result = "consumption-request-logged";
    }
    $old = umask(0007);
    if (!is_dir(dirname($seen))) @mkdir(dirname($seen), 0770, true);
    @file_put_contents($seen, json_encode(["type" => $type, "subtype" => $sub, "env" => (string)($data["environment"] ?? ""), "tx" => $txId, "result" => $result, "at" => gmdate("c")], JSON_UNESCAPED_SLASHES), LOCK_EX);
    umask($old);
    salesLog("apple_notify", ["type" => $type, "subtype" => $sub, "env" => (string)($data["environment"] ?? ""), "tx" => substr($txId, -8), "result" => $result]);
    respond(200, ["ok" => true]);
}

// ---------- Sign in with Apple ----------
function appleJwks(bool $force = false): array {
    $f = dataDir() . "/apple-jwks.json";
    $c = is_file($f) ? json_decode((string)file_get_contents($f), true) : null;
    $fresh = is_array($c) && ($c["exp"] ?? 0) > time();
    $recent = is_array($c) && ($c["at"] ?? 0) > time() - 300;
    if ($fresh && !($force && !$recent)) return $c["keys"] ?? [];
    $r = appleHttp("GET", appleIdBase() . "/auth/keys", []);
    $keys = is_array($r["json"]["keys"] ?? null) ? $r["json"]["keys"] : [];
    if ($r["code"] !== 200 || !$keys) return is_array($c) ? ($c["keys"] ?? []) : [];
    @file_put_contents($f, json_encode(["at" => time(), "exp" => time() + 3600 * 6, "keys" => $keys]), LOCK_EX);
    return $keys;
}
function appleSignInAudiences(): array {
    $out = [APPLE_BUNDLE_ID];
    foreach (explode(",", appleCfg("STISH_APPLE_SIGNIN_AUDIENCES")) as $x) { $x = trim($x); if (preg_match('/^[A-Za-z0-9.-]{3,120}$/', $x)) $out[] = $x; }
    return array_values(array_unique($out));
}
/** Returns verified claims or null. RS256 against Apple's keys, iss, aud (bundle id), exp/iat, sub. */
function verifyAppleIdToken(string $jwt): ?array {
    $parts = explode(".", $jwt);
    if (count($parts) !== 3 || strlen($jwt) > 8000) return null;
    $h = json_decode(appleUnB64u($parts[0]), true); $c = json_decode(appleUnB64u($parts[1]), true);
    if (!is_array($h) || !is_array($c) || ($h["alg"] ?? "") !== "RS256" || empty($h["kid"])) return null;
    $find = function (array $keys) use ($h) { foreach ($keys as $k) if (($k["kid"] ?? "") === $h["kid"]) return $k; return null; };
    $key = $find(appleJwks()) ?? $find(appleJwks(true));
    $pem = $key ? jwkToPem($key) : null;
    if (!$pem) return null;
    if (openssl_verify($parts[0] . "." . $parts[1], appleUnB64u($parts[2]), $pem, OPENSSL_ALGO_SHA256) !== 1) return null;
    $now = time();
    if (($c["iss"] ?? "") !== "https://appleid.apple.com") return null;
    $tokAud = is_array($c["aud"] ?? null) ? $c["aud"] : [(string)($c["aud"] ?? "")];
    if (!array_intersect($tokAud, appleSignInAudiences())) return null;
    if ((int)($c["exp"] ?? 0) < $now - 30 || (int)($c["iat"] ?? 0) > $now + 300) return null;
    if (empty($c["sub"]) || !preg_match('/^[A-Za-z0-9._-]{6,120}$/', (string)$c["sub"])) return null;
    return $c;
}
function appleClientSecret(): ?string {
    $k = appleSiwaKey();
    if (!$k) return null;
    $now = time();
    return appleEs256Jwt(["alg" => "ES256", "kid" => $k["kid"]],
        ["iss" => appleTeamId(), "iat" => $now, "exp" => $now + 3000, "aud" => "https://appleid.apple.com", "sub" => APPLE_BUNDLE_ID], $k["pem"]);
}
/** Exchanges the one-time authorization code for a refresh token we can revoke when the account is deleted. */
function appleExchangeCode(string $code): ?string {
    $secret = appleClientSecret();
    if (!$secret || !preg_match('/^[A-Za-z0-9._-]{10,400}$/', $code)) return null;
    $r = appleHttp("POST", appleIdBase() . "/auth/token", ["Content-Type: application/x-www-form-urlencoded"],
        http_build_query(["client_id" => APPLE_BUNDLE_ID, "client_secret" => $secret, "code" => $code, "grant_type" => "authorization_code"]));
    $rt = (string)($r["json"]["refresh_token"] ?? "");
    if ($rt === "") { salesLog("apple_code_exchange_fail", ["code" => $r["code"], "err" => substr((string)($r["json"]["error"] ?? $r["err"]), 0, 80)]); return null; }
    return $rt;
}
function appleRevoke(string $token): bool {
    $secret = appleClientSecret();
    if (!$secret || $token === "") return false;
    $r = appleHttp("POST", appleIdBase() . "/auth/revoke", ["Content-Type: application/x-www-form-urlencoded"],
        http_build_query(["client_id" => APPLE_BUNDLE_ID, "client_secret" => $secret, "token" => $token, "token_type_hint" => "refresh_token"]));
    return $r["code"] === 200;
}

/** Same account-picking rules as signInIdentity() in sales.php, keyed by the Apple user id. */
function appleSignInIdentity(string $appleSub, string $email, string $nameHint, string $refresh): array {
    $email = strtolower(trim($email));
    $device = authAccountId();
    $how = "";
    $id = indexGet("apple-index", $appleSub);
    if ($id) $how = "returning";
    if (!$id && $email !== "") { $id = indexGet("email-index", $email); if ($id) $how = "email-match"; }
    if (!$id && $device) {
        $d = json_decode((string)file_get_contents(acctFile($device)), true) ?: [];
        if (empty($d["googleSub"]) && empty($d["emailVerified"]) && empty($d["appleSub"])) { $id = $device; $how = "this-device"; }
    }
    if (!$id) {
        if (!rateHit("new:" . clientIpHash(), NEW_ACCOUNTS_PER_IP_DAY, 86400)) respond(429, ["error" => "Too many new players from here today. Please try again tomorrow."]);
        $id = newAccountRecord()["id"]; $how = "new";
    }
    updateAccount($id, function (&$a) use ($appleSub, $email, $nameHint, $refresh) {
        if (empty($a["appleSub"])) $a["appleSub"] = $appleSub;
        if ($refresh !== "") $a["appleRefresh"] = $refresh;
        if ($email !== "") { $a["emailVerified"] = $email; $a["email"] = $email; }
        if (($a["nick"] ?? "") === "" && $nameHint !== "") $a["nick"] = cleanText($nameHint, 24);
    });
    indexSet("apple-index", $appleSub, $id);
    if ($email !== "") indexSet("email-index", $email, $id);
    $token = issueToken($id);
    $left = ($device && $device !== $id) ? (int)((json_decode((string)file_get_contents(acctFile($device)), true) ?: [])["points"] ?? 0) : 0;
    salesLog("signin", ["account" => $id, "how" => $how, "via" => "apple"]);
    return ["id" => $id, "token" => $token, "me" => updateAccount($id, fn(&$a) => publicMe($a)), "how" => $how, "previousDevicePoints" => $left];
}

// ---------- account deletion hook ----------
// Deletion itself is account-delete.php (POST /api/me/delete). Apple also requires revoking the user's
// Sign in with Apple tokens, so before that route runs we note the Apple link and, once the account file
// is really gone, revoke the token and drop the apple-index entry.
function appleIndexDrop(string $name, string $acct): void {
    $f = dataDir() . "/" . $name . ".json";
    if (!is_file($f)) return;
    lockedJson($f, function (&$d) use ($acct) { if (!is_array($d)) return; foreach ($d as $k => $v) if ($v === $acct) unset($d[$k]); });
}
function appleDeleteHook(): void {
    $id = authAccountId();
    if (!$id) return;
    $a = json_decode((string)@file_get_contents(acctFile($id)), true) ?: [];
    $refresh = (string)($a["appleRefresh"] ?? "");
    $hasApple = !empty($a["appleSub"]);
    register_shutdown_function(function () use ($id, $refresh, $hasApple) {
        if (is_file(acctFile($id))) return; // not deleted (bad confirm, rate limit, error)
        if ($hasApple) appleIndexDrop("apple-index", $id);
        $revoked = $refresh !== "" ? appleRevoke($refresh) : null;
        if ($hasApple) salesLog("apple_account_deleted", ["account" => $id, "revoked" => $revoked]);
    });
}

// ---------- routes (called before salesRoutes) ----------
function appleRoutes(string $path): void {
    $m = method();
    if ($path === "/api/auth/config" && $m === "GET") {
        respond(200, ["google" => googleClientId() ?: null, "email" => emailLoginOn(), "apple" => appleSignInOn(), "googleIos" => googleIosClientId() ?: null]);
    }
    if ($path === "/api/auth/apple" && $m === "POST") {
        if (!appleSignInOn()) respond(404, ["error" => "Sign in with Apple isn’t switched on."]);
        if (!rateHit("a:" . clientIpHash(), 30, 3600)) respond(429, ["error" => "Too many tries. Please wait a bit."]);
        $body = readJson();
        $claims = verifyAppleIdToken((string)($body["identityToken"] ?? ""));
        if (!$claims) { salesLog("apple_bad_token"); respond(401, ["error" => "Sign in with Apple didn’t go through. Please try again."]); }
        $email = (string)($claims["email"] ?? "");
        $verified = ($claims["email_verified"] ?? false) === true || ($claims["email_verified"] ?? "") === "true";
        $email = ($verified && filter_var($email, FILTER_VALIDATE_EMAIL)) ? $email : "";
        $code = (string)($body["authorizationCode"] ?? "");
        $refresh = $code !== "" ? (appleExchangeCode($code) ?? "") : "";
        respond(200, appleSignInIdentity((string)$claims["sub"], $email, (string)($body["givenName"] ?? ""), $refresh));
    }
    if ($path === "/api/me/delete" && $m === "POST") appleDeleteHook(); // then account-delete.php handles it
    if ($path === "/api/apple/packs" && $m === "GET") {
        $packs = [];
        foreach (applePacks() as $k => $p) $packs[] = ["productId" => $k, "sits" => $p["sits"], "label" => $p["label"], "tag" => $p["tag"] ?? ""];
        $id = authAccountId();
        respond(200, ["enabled" => appleSalesEnabled(), "packs" => $packs, "accountTag" => $id ? appleAccountToken($id) : ""]);
    }
    if ($path === "/api/apple/verify" && $m === "POST") appleVerifyRoute();
    if ($path === "/api/apple/notify" && $m === "POST") appleNotifyRoute();
}
