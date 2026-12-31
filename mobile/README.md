# TripSathi for Android

The signed test APK connects to [TripSathi on Railway](https://tripsathi-production.up.railway.app). Use the same account as the website. Browsing, recommendations and building itineraries work as a guest. Administration stays on the web.

## Install on a phone

Use Android 8.0 (API 26) or later. Copy `output/android/TripSathi-1.0.0-beta01.apk` to the phone and open it in Files. If Android asks, allow that file manager to install the app. You can switch the permission off again afterwards. Developers can also use `adb install -r output/android/TripSathi-1.0.0-beta01.apk` from the repository root. Keep the matching signing key for later updates.

## Try a trip

1. Under **Plan trip**, choose three days, four travelers, NPR 60,000, Nature and Wildlife. Compare Best Match, AI Match when available, and Shared Interests. An optional note is sent for matching and omitted from saved trips.
2. Open Chitwan, compare outbound transport, preview nearby stops and undo a change. Cost cards distinguish simulated estimates, missing quotes and possible overruns. Expand each category to inspect charges.
3. Select **Save plan**. Sign in or register if prompted. The itinerary is saved to the web account. Reopen the saved snapshot on the phone, then choose **Download for 30 days** and confirm the phone lock.
4. In airplane mode, relaunch and choose **Saved → Unlock offline trips**. The catalog and previously viewed destination details also work offline. New matches, edits and account changes require a connection.
5. At the end of the itinerary, choose **Share PDF** for the Android share sheet or **Save PDF** to select a file location.

## Build

Use JDK 17, the Android SDK command-line tools, a recent Android Studio with Android Gradle Plugin 9.2 support or the included Gradle 9.4.1 wrapper, and a network connection for the first build. Open the `mobile` directory as the Gradle project. Set `JAVA_HOME` and `ANDROID_HOME` for your installation.

```bash
cd mobile
"$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" "platform-tools" "platforms;android-37.1" "build-tools;36.0.0"
./gradlew :shared:testAndroidHostTest :androidApp:assembleDebug
```

The default debug build uses Railway and a development certificate. Its package is `com.tripsathi.app` so it cannot update the signed test build. The GitHub Android workflow runs the host tests and builds the debug and test APKs on mobile changes. The artifact uses the runner's debug certificate. Use the QA build for persistent phone installs.

### Signed testing build

Run `mobile/build-apk.sh` from the repository root. It runs the shared tests, assembles a non-debuggable QA build against Railway, verifies its signature and places the APK and SHA-256 checksum under `output/android`. No private keys or APKs are in version control. On the original Linux build machine the script can locate the installed JDK, SDK and signing files automatically.

The signing directory defaults to `~/.local/share/tripsathi-mobile`. Back up only `testing.p12` and `signing.pass` in secure storage. Set `TRIPSATHI_KEYS` to the absolute path of a different private directory when needed. To create a **new, independent** testing identity on a fresh machine, use the commands below. A new key requires its own Google Android client registration and does not allow updates over the original APK.

```bash
set -e
umask 077
export TRIPSATHI_KEYS="$HOME/.local/share/tripsathi-mobile"
mkdir -p "$TRIPSATHI_KEYS"
test ! -e "$TRIPSATHI_KEYS/testing.p12"
test ! -e "$TRIPSATHI_KEYS/signing.pass"
openssl rand -hex 24 > "$TRIPSATHI_KEYS/signing.pass"
keytool -genkeypair -storetype PKCS12 -keystore "$TRIPSATHI_KEYS/testing.p12" \
  -storepass:file "$TRIPSATHI_KEYS/signing.pass" -alias tripsathi \
  -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=TripSathi Android Testing"
```

### Google sign-in

The app uses Android Credential Manager with the server's web client ID and a fresh server challenge. In [Google Auth Platform](https://console.cloud.google.com/auth/clients) create an **Android** OAuth client in the same project as the TripSathi web client. Use the package and certificate below for the first signed QA APK. [Google's Android sign-in guide](https://codelabs.developers.google.com/sign-in-with-google-android) explains the two client registrations.

| Setting | QA build |
| --- | --- |
| Package | `com.tripsathi.app` |
| Certificate SHA-1 | `BF:AF:F3:C0:45:7C:4A:98:07:58:22:CD:77:B2:10:11:C6:62:8A:2E` |

No OAuth client secret is needed on the phone. Test on a Google Play services device with a signed-in Google account. Existing email users can connect Google through Account. Verify that password login and Google login for a linked account show the same saved trips.

## Local development and testing

Start an isolated seeded backend on port 8000 using the [project quick start](../README.md#quick-start). Avoid pointing the development backend at production. The local build uses the separate package `com.tripsathi.app.dev` and limits cleartext traffic to the local addresses below.

```bash
cd mobile
# Running Android emulator
./gradlew :androidApp:installDebug -PlocalApi=http://10.0.2.2:8000
./gradlew :androidApp:connectedDebugAndroidTest -PlocalApi=http://10.0.2.2:8000
# USB phone with debugging enabled
adb reverse tcp:8000 tcp:8000
./gradlew :androidApp:installDebug -PlocalApi=http://127.0.0.1:8000
```

Use a clean emulator for the UI test. Its account lifecycle test creates and deletes a disposable account on the emulator's local backend. The catalog test expects the ten seeded destinations and checks edits, unavailable timing and multi-page PDF rendering. Both tests skip unless configured for `10.0.2.2`. Host tests use a mock HTTP engine and an in-memory store. For a manual security check, download a saved trip, force-stop the app, enter airplane mode, unlock the copy, background the app and confirm it locks again. Sign out while offline and verify that the download disappears while the server copy remains.

## Architecture and privacy

- `shared/src/commonMain` holds the Compose Multiplatform screens and string resources, Navigation 3 routes, ViewModel and StateFlow, Ktor client, Kotlin serialization models and Room database. The catalog, server messages and PDF copy are in English. Amounts use NPR and schedules use Nepal time.
- `androidApp` provides the Koin composition root, Android Keystore, device credentials, Google, email and browser intents, and PDF rendering and sharing. Public catalog records are cached on the phone. The session cookie is encrypted and sent only to first-party account routes. Google challenge state stays in memory.
- A saved trip is downloaded only on explicit request. The snapshot is encrypted with a separate authentication-bound Android Keystore key. It expires 30 days after download, independent of the seven-day online session. Expiry is checked on launch, resume, unlock, opening a copy and periodically while running, using the device clock. The app removes offline copies on sign-out, deletion, or when it detects a different stable account ID. Remote removals are reconciled on successful refresh. PDFs exported outside the app have their own lifetime.
- Android is the only application target in this release. The shared project also declares iOS device and Apple Silicon simulator targets with the Darwin client engine. The future iOS app needs its own host, storage, identity and sharing integrations, plus a macOS build and device testing.
