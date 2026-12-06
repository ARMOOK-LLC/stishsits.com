<?php
// StishSits: block a player (App Store rule 1.2 for apps with user posts; also on web and Android).
//   POST /api/blocks        {"postId": "..."}   (X-Stish-Auth) -> hide that post's owner from you
//   POST /api/blocks/clear  {}                  (X-Stish-Auth) -> unblock everyone
//   GET  /api/wall          when you have blocks: the same Wall minus blocked players' posts and comments
// Blocks are a list of account ids kept in your own account file.
declare(strict_types=1);
if (!defined("STISH_API")) { http_response_code(404); exit; }

const BLOCKS_MAX = 500;

function blocksFor(?string $id): array {
    if (!$id) return [];
    $a = json_decode((string)@file_get_contents(acctFile($id)), true) ?: [];
    return array_values(array_filter((array)($a["blocked"] ?? []), "is_string"));
}

function blockRoutes(string $path, string $dbPath): void {
    $m = method();
    if ($path === "/api/wall" && $m === "GET") {
        $blocked = blocksFor(authAccountId());
        if (!$blocked) return; // normal Wall handler
        $set = array_flip($blocked);
        $db = loadDb($dbPath);
        foreach ($db["comments"] as $pid => $list) {
            $db["comments"][$pid] = array_values(array_filter((array)$list, fn($c) => !isset($set[(string)($c["userId"] ?? "")])));
        }
        $posts = array_values(array_filter($db["posts"], fn($p) => empty($p["hidden"]) && !isset($set[(string)($p["userId"] ?? "")])));
        usort($posts, fn($a, $b) => ($b["at"] <=> $a["at"]));
        respond(200, ["posts" => array_map(fn($p) => publicPost($db, $p), $posts)]);
    }
    if ($path === "/api/blocks" && $m === "POST") {
        $id = requireAuth();
        $body = readJson();
        $postId = (string)($body["postId"] ?? "");
        $commentId = (string)($body["commentId"] ?? "");
        if (!preg_match('/^[A-Za-z0-9_-]{1,80}$/', $postId)) respond(400, ["error" => "Pick a post to block."]);
        if (!rateHit("block:" . $id, 60, 3600)) respond(429, ["error" => "Please wait a bit."]);
        $db = loadDb($dbPath);
        $who = "";
        foreach ($db["posts"] as $p) if (($p["id"] ?? "") === $postId) { $who = (string)($p["userId"] ?? ""); break; }
        if ($commentId !== "") {
            $who = "";
            foreach ((array)($db["comments"][$postId] ?? []) as $c) if ((string)($c["id"] ?? "") === $commentId) { $who = (string)($c["userId"] ?? ""); break; }
        }
        if ($who === "") respond(404, ["error" => "That post is gone."]);
        if ($who === $id) respond(400, ["error" => "That’s you."]);
        $n = updateAccount($id, function (&$a) use ($who) {
            $list = array_values(array_filter((array)($a["blocked"] ?? []), "is_string"));
            if (!in_array($who, $list, true)) $list[] = $who;
            $a["blocked"] = array_slice($list, -BLOCKS_MAX);
            return count($a["blocked"]);
        });
        salesLog("block", ["account" => $id, "count" => $n]);
        respond(200, ["ok" => true, "blocked" => $n]);
    }
    if ($path === "/api/blocks/clear" && $m === "POST") {
        $id = requireAuth();
        updateAccount($id, function (&$a) { $a["blocked"] = []; });
        respond(200, ["ok" => true, "blocked" => 0]);
    }
}
