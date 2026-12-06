import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const src = path.join(root, "node_modules/@mediapipe/tasks-vision");
const dest = path.join(root, "www/vendor/tasks-vision");
if (!fs.existsSync(src)) {
  console.warn("skip vendor-mediapipe: @mediapipe/tasks-vision not installed yet");
  process.exit(0);
}
fs.mkdirSync(dest, { recursive: true });
const wasmSrc = path.join(src, "wasm");
if (fs.existsSync(wasmSrc)) {
  fs.cpSync(wasmSrc, path.join(dest, "wasm"), { recursive: true });
}
// ESM entry used by the web app
const candidates = ["vision_bundle.mjs", "vision.mjs", "index.mjs"];
const pkg = JSON.parse(fs.readFileSync(path.join(src, "package.json"), "utf8"));
const exp = pkg.module || pkg.exports?.["."]?.import || pkg.main;
const entry = path.join(src, exp || "vision_bundle.mjs");
if (fs.existsSync(entry)) {
  fs.copyFileSync(entry, path.join(dest, "vision_bundle.mjs"));
} else {
  for (const c of candidates) {
    const p = path.join(src, c);
    if (fs.existsSync(p)) { fs.copyFileSync(p, path.join(dest, "vision_bundle.mjs")); break; }
  }
}
console.log("vendored MediaPipe tasks-vision into www/vendor/tasks-vision");
