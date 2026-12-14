# SylvaRune: Forest Defense

Just experimenting for fun; no practical purpose.

**[v1.5.0 · First Light](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/tag/v1.5.0)** brings a new woodland camp, five illustrated battlefields, four original tracks and an optional Relaxed difficulty.

**森符秘境：守林誓约** — a personal, offline tower defense game made with Godot 4.5.1, with Android and macOS builds. The interface and full character/world stories support English and Simplified Chinese. New saves default to English; change the language in Settings.

![First Light camp on macOS](docs/releases/1.5.0/camp.jpg)

## Download and play

Choose your platform below or visit **[Releases](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/latest)**. To edit the game, use **Code → Download ZIP** and open the project in Godot.

| File | Purpose |
| --- | --- |
| [SylvaRune-1.5.0-Android.apk](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/download/v1.5.0/SylvaRune-1.5.0-Android.apk) | Install on Android 7.0 or later and play in landscape. Update the previous APK in place to keep your save. |
| [SylvaRune-1.5.0-macOS-Universal.zip](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/download/v1.5.0/SylvaRune-1.5.0-macOS-Universal.zip) | Unzip and open on an Intel or Apple silicon Mac running macOS 11 or later. |
| [SylvaRune-1.5.0-code1005001-Android.aab](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/download/v1.5.0/SylvaRune-1.5.0-code1005001-Android.aab) | Android App Bundle for Play Console and testing tools. For direct installation, choose the APK. |
| [SHA256SUMS.txt](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/download/v1.5.0/SHA256SUMS.txt) | Checksums of the downloadable builds. |

**安卓手机** 下载 APK 即可安装。已装 1.4.0 测试版的玩家可直接更新，保留进度。**Mac 电脑** 下载通用版 ZIP，解压后打开应用。游戏支持简体中文和英语，可在 Settings 中切换。

The macOS app is signed locally and has no Apple notarization.

## What's included

- Five chapters with 25 distinct stage layouts, multiple routes and multi-core defenses.
- 18 playable wardens, 35 enemy/boss types, skills, directional deployment and redeployment.
- Animated squad selection, touch/mouse drag deployment, collapsible battle briefing and stage stories.
- Campaign progression, free practice and an endless mode with blessings.
- Character gallery and world/story archive, readable even before content is unlocked.
- Original character portraits and four-direction animation atlases, new illustrated environments, terrain overlays drawn from the level data and four new music tracks.
- Standard or Relaxed difficulty in campaign and practice. Call a wave early to earn up to five deployment points.
- Local saves and offline play; Android and macOS keep their own progress.

![Squad preparation on macOS](docs/releases/1.5.0/squad.jpg)

![Forest battle on macOS](docs/releases/1.5.0/forest.jpg)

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
python3 tools/build_macos.py --engine /path/to/Godot --arch universal --zip
```

See [macOS build details](docs/BUILD.md).

**Android APK/AAB** — requires the Android SDK, compatible JDK, Godot 4.5.1 Android templates and your own private signing keystore. Supply the password through `SYLVARUNE_KEYSTORE_PASSWORD`; see [Android build commands](docs/ANDROID_BUILD.md). The repository includes the existing APK and AAB export parameters and the AAB packaging helper.

| Android build | versionName | versionCode |
| --- | --- | --- |
| Direct-install APK | `1.5.0-test.1` | `1005000` |
| AAB | `1.5.0` | `1005001` |

The existing Android application ID is `com.sylvarune.td.preview`. Updating an installed copy requires its original signing identity. Private signing keys, passwords, local SDKs and editor caches are excluded from this repository.

## Screenshots and validation

The screenshots above come from the packaged macOS game. The [1.5.0 release notes](docs/releases/1.5.0/README.md) cover device testing, simulation measurements and build checks. See the [download manifest](docs/releases/1.5.0/download-manifest.json) for file sizes and SHA-256 hashes. The [1.4.0 records](docs/releases/1.4.0/) and [earlier Android emulator screenshots](docs/screenshots/) remain available.

## Notices

See [NOTICE.md](NOTICE.md) for project and third-party notices. Godot/component notices, the font license and other bundled dependency notices remain with their respective files. Public visibility does not grant an additional license to the project artwork or code.
