# SylvaRune: Forest Defense

Just experimenting for fun; no practical purpose.

**森符秘境：守林誓约** — a personal, offline tower defense game made with Godot 4.5.1, with Android and macOS builds. The interface and full character/world stories support English and Simplified Chinese. New saves default to English; change the language in Settings.

![Wardens' camp](docs/screenshots/03_wardens_camp.png)

## Download and play

Open **[Releases](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/latest)** for the playable builds. GitHub's **Code → Download ZIP** downloads the editable project, not an installed game.

| File | Purpose |
| --- | --- |
| [SylvaRune-1.4.0-Android.apk](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/download/v1.4.0/SylvaRune-1.4.0-Android.apk) | Direct installation on an Android phone, API 24 or later; play in landscape. |
| [SylvaRune-1.4.0-macOS-x86_64.zip](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/download/v1.4.0/SylvaRune-1.4.0-macOS-x86_64.zip) | Unzip and open the included app on an Intel Mac, macOS 11 or later. |
| [SylvaRune-1.4.0-code1004001-Android.aab](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/download/v1.4.0/SylvaRune-1.4.0-code1004001-Android.aab) | Android App Bundle for Play Console/testing tools; cannot be installed by tapping it on a phone. |
| [SHA256SUMS.txt](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/download/v1.4.0/SHA256SUMS.txt) | Checksums of the downloadable builds. |

**手机试玩：** 下载 APK 后安装；已有旧版时选择更新，保留原有存档。**电脑试玩：** 下载 macOS ZIP，解压后打开其中的应用。目前提供的电脑安装包为 Intel macOS 版。

The macOS app uses local ad-hoc signing and is not Apple-notarized. These are personal test builds; this repository does not indicate Google Play or Apple store approval.

## What's included

- Five chapters with 25 distinct stage layouts, multiple routes and multi-core defenses.
- 18 playable wardens, 35 enemy/boss types, skills, directional deployment and redeployment.
- Animated squad selection, touch/mouse drag deployment, collapsible battle briefing and stage stories.
- Campaign progression, free practice and an endless mode with blessings.
- Character gallery and world/story archive, readable even before content is unlocked.
- Delivered character portraits and four-direction animation atlases, Blender-rendered backgrounds, animated terrain effects, music and sound effects.
- Local saves and offline play; Android and macOS keep their own progress.

![Squad preparation](docs/screenshots/02_squad_preparation.png)

## Open the source project

1. Download or clone this repository.
2. Install **Godot 4.5.1 Standard** from [godotengine.org](https://godotengine.org/download/archive/4.5.1-stable/).
3. Import the root `project.godot`, allow the assets to import, and press **F5**.

| Directory | Contents |
| --- | --- |
| `game/`, `main.tscn` | Simulation, presentation, UI and game services. |
| `data/` | Game definitions, 25 maps, localization and complete bilingual narrative. |
| `assets/` | Runtime art, portraits, animation atlases, fonts and audio. |
| `art_source/`, `audio_source/`, `narrative_source/` | Editable source assets, Blender scenes, music sources and story manuscripts. |
| `tools/` | Importers, generation tools, Android APK/AAB and macOS build scripts. |
| `tests/`, `docs/`, `asset_docs/` | Existing checks, validation records and integration notes. |
| `store/` | Store icon/feature graphic and store-description drafts. |

## Build

Install the matching Godot export templates and the platform tools first. Build tools and SDKs are not bundled with the project.

**macOS** — requires macOS command-line developer tools and Godot 4.5.1:

```sh
python3 tools/build_macos.py --engine /path/to/Godot --zip
```

See [macOS build details](docs/BUILD.md).

**Android APK/AAB** — requires the Android SDK, compatible JDK, Godot 4.5.1 Android templates and your own private signing keystore. Supply the password through `SYLVARUNE_KEYSTORE_PASSWORD`; see [Android build commands](docs/ANDROID_BUILD.md). The repository includes the existing APK and AAB export parameters and the AAB packaging helper.

| Android build | versionName | versionCode |
| --- | --- | --- |
| Direct-install APK | `1.4.0-test.1` | `1004000` |
| AAB | `1.4.0` | `1004001` |

The existing Android application ID is `com.sylvarune.td.preview`. Updating an installed copy requires its original signing identity. Private signing keys, passwords, local SDKs and editor caches are excluded from this repository.

## Screenshots and validation

The screenshots in `docs/screenshots/` are actual captures of the existing APK running in an Android emulator. They are not physical-phone captures or new gameplay validation of the AAB. Existing automated reports are retained as historical evidence; uploading the project does not constitute a new full gameplay or balance test. The AAB passed packaging/signature checks and emulator installation/launch checks; its full visual gameplay has not been verified. See the [AAB validation record](docs/releases/1.4.0/android-aab-validation.json), [macOS build record](docs/releases/1.4.0/macos-validation.json), [download hashes](docs/releases/1.4.0/download-manifest.json), [source release validation](docs/release-validation-1.4.0.json) and [Android notes](docs/ANDROID_TEST.md).

## Notices

See [NOTICE.md](NOTICE.md) for project and third-party notices. Godot/component notices, the font license and other bundled dependency notices remain with their respective files. Public visibility does not grant an additional license to the project artwork or code.
