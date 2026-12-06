#!/usr/bin/env bash
# Build a Play-signed release AAB (and a sideload APK) for StishSits.
#
#   /workspace/stishsits-app/scripts/build-release.sh
#
# Reads the upload keystore from /home/box/secure/stishsits-android/.
# Writes a gitignored android/keystore.properties for Gradle, syncs the current
# www/ snapshot into the Android project, disables WebView debugging in the
# packaged config only, and copies the signed artifacts to store/.
#
# Safe to re-run after feature work lands in www/. Bump versionCode in
# android/app/build.gradle before a new Play upload.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SECURE="${STISHSITS_KEYSTORE_DIR:-/home/box/secure/stishsits-android}"
ANDROID_ENV="${ANDROID_ENV_SH:-$HOME/android-env.sh}"

if [[ -f "$ANDROID_ENV" ]]; then
  # shellcheck disable=SC1090
  source "$ANDROID_ENV"
fi
# android-env.sh points JAVA_HOME at $HOME/jdk (Temurin 17). Capacitor 8 / this
# project compile with Java 21, which is how the debug APKs were built.
export JAVA_HOME="${STISHSITS_JAVA_HOME:-$HOME/jdk21}"
export ANDROID_SDK_ROOT="${ANDROID_SDK_ROOT:-$HOME/android-sdk}"
export ANDROID_HOME="${ANDROID_HOME:-$ANDROID_SDK_ROOT}"
export PATH="$JAVA_HOME/bin:$ANDROID_SDK_ROOT/cmdline-tools/latest/bin:$ANDROID_SDK_ROOT/platform-tools:$PATH"

cd "$ROOT"

for f in stishsits-upload.jks keystore.pass key.pass key.alias; do
  if [[ ! -f "$SECURE/$f" ]]; then
    echo "Missing $SECURE/$f" >&2
    exit 1
  fi
done

umask 077
# Gitignored. Passwords are copied from the secure dir, never echoed.
PROPS="$ROOT/android/keystore.properties"
{
  printf 'storeFile=%s\n' "$SECURE/stishsits-upload.jks"
  printf 'storePassword=%s\n' "$(cat "$SECURE/keystore.pass")"
  printf 'keyAlias=%s\n' "$(tr -d '[:space:]' < "$SECURE/key.alias")"
  printf 'keyPassword=%s\n' "$(cat "$SECURE/key.pass")"
} > "$PROPS"
chmod 600 "$PROPS"

printf 'sdk.dir=%s\n' "$ANDROID_SDK_ROOT" > "$ROOT/android/local.properties"

echo "Syncing current www/ into the Android project..."
npx cap sync android

# Do not change the repo capacitor.config.json (debug builds still want it).
# Only the packaged copy inside the release artifact should disable debugging.
PACKAGED="$ROOT/android/app/src/main/assets/capacitor.config.json"
if [[ -f "$PACKAGED" ]]; then
  python3 -c '
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
data = json.loads(p.read_text())
android = data.setdefault("android", {})
android["webContentsDebuggingEnabled"] = False
p.write_text(json.dumps(data, indent=2) + "\n")
' "$PACKAGED"
  echo "Disabled webContentsDebuggingEnabled in the packaged Capacitor config."
fi

echo "Building signed bundleRelease (and apk for sideload checks)..."
cd "$ROOT/android"
./gradlew --no-daemon \
  -Dorg.gradle.jvmargs="-Xmx4096m -XX:MaxMetaspaceSize=512m" \
  bundleRelease assembleRelease

AAB="$ROOT/android/app/build/outputs/bundle/release/app-release.aab"
APK="$ROOT/android/app/build/outputs/apk/release/app-release.apk"
if [[ ! -f "$AAB" ]]; then
  echo "Gradle finished but no AAB at $AAB" >&2
  exit 1
fi

VERSION="$(python3 -c '
import re, sys
from pathlib import Path
text = Path(sys.argv[1]).read_text()
m = re.search(r"versionName\s+\"([^\"]+)\"", text)
print(m.group(1) if m else "unknown")
' "$ROOT/android/app/build.gradle")"

DEST_DIR="$ROOT/store"
mkdir -p "$DEST_DIR"
DEST_AAB="$DEST_DIR/StishSits-${VERSION}.aab"
DEST_APK="$DEST_DIR/StishSits-${VERSION}.apk"
cp -f "$AAB" "$DEST_AAB"
chmod 644 "$DEST_AAB"
if [[ -f "$APK" ]]; then
  cp -f "$APK" "$DEST_APK"
  chmod 644 "$DEST_APK"
fi

echo
echo "Signed AAB: $DEST_AAB ($(wc -c < "$DEST_AAB") bytes)"
if [[ -f "$DEST_APK" ]]; then
  echo "Sideload APK (not for Play): $DEST_APK ($(wc -c < "$DEST_APK") bytes)"
fi

APKSIGNER="$(ls "$ANDROID_SDK_ROOT"/build-tools/*/apksigner 2>/dev/null | sort | tail -n1 || true)"
if [[ -n "${APKSIGNER:-}" && -f "$DEST_APK" ]]; then
  echo "apksigner verify:"
  "$APKSIGNER" verify --print-certs "$DEST_APK" | sed -n "1,20p"
fi

echo
echo "Done. Rebuild after www/ feature work merges. Bump versionCode if this AAB was already uploaded to Play."
