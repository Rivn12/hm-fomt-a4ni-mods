#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_HOME:-/opt/android-sdk}"
BT="$SDK/build-tools/35.0.0"
PLATFORM="$SDK/platforms/android-35/android.jar"

SRC_DIR="$PROJECT_DIR/app/src/main/java"
ASSETS_DIR="$PROJECT_DIR/app/src/main/assets"
RES_DIR="$PROJECT_DIR/app/src/main/res"
MANIFEST="$PROJECT_DIR/app/src/main/AndroidManifest.xml"
OUT_DIR="$PROJECT_DIR/build_direct"

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR/classes" "$OUT_DIR/dex" "$OUT_DIR/gen" "$OUT_DIR/res"

echo "[1/7] Compiling resources (app icon) with aapt2 compile..."
"$BT/aapt2" compile --dir "$RES_DIR" -o "$OUT_DIR/res/compiled.zip"

echo "[2/7] Linking manifest, resources & assets with aapt2 link..."
"$BT/aapt2" link \
  -o "$OUT_DIR/base.apk" \
  -I "$PLATFORM" \
  --manifest "$MANIFEST" \
  --java "$OUT_DIR/gen" \
  -A "$ASSETS_DIR" \
  -0 gba \
  -0 wasm \
  -0 data \
  -0 ips \
  --auto-add-overlay \
  "$OUT_DIR/res/compiled.zip"

echo "[3/7] Compiling Java sources with javac..."
javac -source 11 -target 11 \
  -cp "$PLATFORM" \
  -d "$OUT_DIR/classes" \
  "$SRC_DIR/com/fomt/launcher/LocalAssetServer.java" \
  "$SRC_DIR/com/fomt/launcher/MainActivity.java"

echo "[4/7] Dexing bytecode with d8..."
"$BT/d8" \
  --lib "$PLATFORM" \
  --min-api 26 \
  --output "$OUT_DIR/dex" \
  $(find "$OUT_DIR/classes" -name "*.class")

echo "[5/7] Adding classes.dex into APK..."
cp "$OUT_DIR/base.apk" "$OUT_DIR/unaligned.apk"
(cd "$OUT_DIR/dex" && zip -q -u "$OUT_DIR/unaligned.apk" classes.dex)

echo "[6/7] Aligning APK with zipalign..."
"$BT/zipalign" -f -p 4 "$OUT_DIR/unaligned.apk" "$OUT_DIR/aligned.apk"

echo "[7/7] Signing APK with apksigner..."
KEYSTORE="$HOME/.android/debug.keystore"
if [ ! -f "$KEYSTORE" ]; then
  mkdir -p "$HOME/.android"
  keytool -genkeypair -v -keystore "$KEYSTORE" \
    -storepass android -alias androiddebugkey -keypass android \
    -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Android Debug,O=Android,C=US" >/dev/null 2>&1
fi

FINAL_APK="$PROJECT_DIR/FoMT-Launcher-A4NI-debug.apk"
"$BT/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-pass pass:android \
  --ks-key-alias androiddebugkey \
  --key-pass pass:android \
  --out "$FINAL_APK" \
  "$OUT_DIR/aligned.apk"

echo "[+] Verifying APK signature..."
"$BT/apksigner" verify --print-certs "$FINAL_APK"
ls -lh "$FINAL_APK"
