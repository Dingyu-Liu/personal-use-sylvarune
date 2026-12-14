# SylvaRune: Forest Defense · Android build 1.5.0

完整 Godot 4.5.1 源码；入口 `project.godot`。仓库同时包含 macOS、Android APK 与 Android AAB 导出预设。

`game/` 保存玩法与界面；`data/` 保存25关、18人及全部中英文剧情；`assets/` 保存游戏运行素材。
`art_source/`、`audio_source/`、`narrative_source/` 保存可编辑原始素材、Blender场景和剧情原稿；`tests/` 保存检查脚本。
`tools/` 保存 Android 构建、原始素材导入和验证工具；Godot及Android SDK单独安装，不随源码携带。

## 本地运行

用 Godot 4.5.1 打开 `project.godot`，等待重新导入素材，按 F6/F5 运行。
重新导入将自动生成 `.godot/`，本交付未携带这类机器缓存。

## 构建 Android APK

安装 Godot 4.5.1 的 Android 导出模板、Android SDK build-tools/platform-tools 和 JDK 17 或兼容版本。
在 Godot Editor Settings → Export → Android 中设置 SDK/JDK 路径。
在 Android Test APK 预设设置签名密钥，再导出 Release APK。
也可运行：

    python3 tools/build_android.py --engine /path/to/Godot --sdk /path/to/Android/sdk --java /path/to/JDK --keystore /path/to/signing.keystore --key-alias YOUR_ALIAS

密钥密码通过 `SYLVARUNE_KEYSTORE_PASSWORD` 环境变量提供。
覆盖已有安装时请沿用原包名和签名密钥。
签名私钥未放入仓库；原密钥由项目作者在本机单独保管。

已有测试 APK：`com.sylvarune.td.preview`，versionName `1.5.0-test.1`，versionCode `1005000`。
APK 签名证书与 1.4.0 一致，可直接安装更新。

Godot/font license copies are in `tools/godot_licenses/` and `assets/fonts/OFL.txt`.

## 构建 Android AAB · 1.5.0 / 1005001

AAB 文件是 Google Play 的提交格式；不能像 APK 一样在手机直接点开安装。
本次 AAB 复用原包名 `com.sylvarune.td.preview` 和原签名，versionName `1.5.0`、versionCode `1005001`，最低 API 24、target SDK 36。
需要在手机上直接试玩时，请从 [GitHub Releases](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/tag/v1.5.0) 下载 APK。

已附可复现构建脚本 `tools/build_android_aab.py`、Android protobuf manifest 工具 `tools/SetBundleTargetSdk.java`，以及 Google 官方 `tools/android_bundle/bundletool-all-1.18.3.jar`。
需要另行安装 Godot 4.5.1、同版本 Android APK 导出模板、Android SDK build-tools 36.0.0 和完整 JDK（17 或兼容版本）。

    python3 tools/build_android_aab.py --engine /path/to/Godot --sdk /path/to/Android/sdk --java /path/to/JDK --release-template /path/to/4.5.1.stable/android_release.apk --bundletool tools/android_bundle/bundletool-all-1.18.3.jar --keystore /path/to/signing.keystore --key-alias YOUR_ALIAS

密码只通过 `SYLVARUNE_KEYSTORE_PASSWORD` 环境变量提供。不要将私钥或密码加入源码。
脚本输出到 `delivery/android/`，也可用 `--output /path/to/output` 指定目录；运行期间临时修改导出设置并在退出时恢复。

构建采用 Godot 官方 release APK 模板导出游戏，再通过 Android aapt2 转换 protobuf 资源、Google bundletool 构建真正的 AAB，最后由 jarsigner 签名；无需 Gradle、NDK 或重编译 Godot 引擎。
Godot APK 模板的 Java/native 引擎沿用官方 4.5.1（compile SDK 35）；最终 protobuf manifest 的 target SDK 设为 36。
Godot 4.5.1 APK 导出会省略未使用的 themed_icon.xml、留下资源表引用，脚本会从同版本官方模板补回此资源；不会覆盖自定义图标。
`Android Release AAB` 预设保存发布参数；通过 Godot 编辑器直接导出时则需另外安装完整 Android Gradle build template。

本次发布在 GitHub，未提交到 Google Play。可查阅[构建与验证记录](releases/1.5.0/README.md)和[安装包校验值](releases/1.5.0/download-manifest.json)。
