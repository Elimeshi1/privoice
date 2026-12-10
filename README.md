# Privoice — voice to text, 100% on your phone

Android app (package `com.privoice.app`). Share a voice message, recording or video to it and get the
transcript in a notification within seconds. Everything runs on the device: no account, no cloud, no tracking.
Speech recognition is [dkaraush/tinyasr](https://github.com/dkaraush/tinyasr) (GPL-3.0); the app is GPL-3.0 too.

https://github.com/user-attachments/assets/ab16d1d0-34d8-4183-b2c2-404404404b93

<p align="center">
  <img src="store/screenshots/en-US/1.png" width="22%" alt="Transcripts list">
  <img src="store/screenshots/en-US/2.png" width="22%" alt="Share a voice message, get a notification">
  <img src="store/screenshots/en-US/3.png" width="22%" alt="Copy, share, subtitles">
  <img src="store/screenshots/en-US/4.png" width="22%" alt="Private, 40+ languages">
</p>

Website and privacy policy: https://apps.elimeshi.top/privoice/ (source in the `elimeshi-top` repo).

## Layout

| Path | What |
|---|---|
| `app/` | Android app (Kotlin, Jetpack Compose). Code namespace stays `com.eli.transcriber` because the JNI symbol names depend on it. |
| `app/src/main/java/.../TranscribeService.kt` | Foreground service: decode → language ID → recognize (long files split into parallel pieces on all cores) |
| `app/src/main/java/.../AudioDecoder.kt` | MediaCodec decode; files over 5 min decode in 4 parallel ranges |
| `app/src/main/java/.../Store.kt`, `Subtitles.kt` | Saved transcripts (SQLite, search) and SRT/VTT export |
| `native/` | Rust JNI library `libtranscriber_jni.so` over tinyasr; `pcm.rs` resampler; `lid/` language ID (tinylid translated to C with wasm2c) |
| `native/examples/` | Bench and debugging tools (`bench`, `words`, `rs_cmp`) |
| `patches/tinyasr-beam-guard.patch` | Fix for speech dropped by tinyasr on some pieces; apply to the tinyasr clone |
| `tools/strings_gen.py` | Generates UI strings for all 30 languages (edit the table there, not the XML files) |

Speech models are not bundled: the app downloads the model for each language on demand from the tinyasr
repository (pinned commit) and checks for updates once a day on Wi-Fi.

## Build, in order

1. **tinyasr** (not committed; cloned next to `native/`):
   ```sh
   git clone https://github.com/dkaraush/tinyasr && git -C tinyasr checkout 529f4b1
   git -C tinyasr apply ../patches/tinyasr-beam-guard.patch
   ```
2. **Native library** (needs Rust with `aarch64-linux-android`, `cargo-ndk`, Android NDK):
   ```sh
   cd native && cargo ndk -t arm64-v8a -P 26 -o ../app/src/main/jniLibs build --release
   ```
3. **App** (JDK 21):
   ```sh
   ./gradlew assembleDebug        # debug build, id com.privoice.app.debug
   ./gradlew bundleRelease        # signed AAB for Google Play
   ```
   Release signing reads `../privoice-signing/keystore.properties` (kept outside the repo, never commit it).
   Without it, release builds fall back to the debug key.
4. **Install on a phone**: `adb install --user 0 -r app/build/outputs/apk/debug/app-debug.apk`
   (`--user 0` matters on Samsung phones with Dual Apps, otherwise the app is installed twice).

## Releases

Every version is published on the [Releases](https://github.com/Elimeshi1/privoice/releases) page with a signed APK.
To release: bump `versionCode` and `versionName` in `app/build.gradle.kts`, commit, push to `main`.
The `pre-push` hook (`.githooks/`, enabled with `git config core.hooksPath .githooks` once per clone) sees a version
with no release yet and runs `tools/release.sh` in the background: it builds that exact commit in a clean worktree,
checks the APK is signed with the Privoice key, and creates the release with the APK and the changes since the last
tag (log: `.git/release.log`). The signing key never leaves this machine.

## License

GPL-3.0-or-later, see `LICENSE`.
