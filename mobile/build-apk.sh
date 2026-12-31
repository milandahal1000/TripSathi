#!/usr/bin/env bash
# Run from any directory. Reuse the same private key to install updates over the test APK.
set -euo pipefail
cd "$(dirname "$0")"
tools="$HOME/.local/share/tripsathi-mobile"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
if [[ -z "${JAVA_HOME:-}" && -x "$tools/jdk/bin/java" ]]; then
    export JAVA_HOME="$tools/jdk"
fi
if [[ -n "${JAVA_HOME:-}" ]]; then export PATH="$JAVA_HOME/bin:$PATH"; fi
keys="${TRIPSATHI_KEYS:-$tools}"
if [[ ! -r "$keys/testing.p12" || ! -r "$keys/signing.pass" ]]; then
    echo "Missing testing key. See mobile/README.md for signing instructions." >&2
    exit 1
fi
export TRIPSATHI_KEYS="$(cd "$keys" && pwd)"
./gradlew --console=plain :shared:testAndroidHostTest :androidApp:assembleQa
apk="androidApp/build/outputs/apk/qa/androidApp-qa.apk"
"$ANDROID_HOME/build-tools/36.0.0/apksigner" verify --verbose --print-certs "$apk"
out="../output/android"
mkdir -p "$out"
name="TripSathi-$(sed -n 's/^ *"versionName": "\([^"]*\)".*/\1/p' "$(dirname "$apk")/output-metadata.json").apk"
cp "$apk" "$out/$name"
(
    cd "$out"
    if command -v sha256sum >/dev/null; then
        sha256sum "$name" > "$name.sha256"
    else
        shasum -a 256 "$name" > "$name.sha256"
    fi
    echo "Created $PWD/$name"
)
