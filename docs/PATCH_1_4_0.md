# 1.4.0 · 角色与剧情档案

本版接入 2026-12-04 新文稿与最新 App 图标，提供完整的离线中文／英文阅读。

- 营地新增 **Character gallery / 角色总览**：18 张全身立绘卡片和名字；详情右侧放大原立绘，中间阅读简介、主要经历、完整个人故事，支持前后切换。无解锁门槛。
- 营地新增 **Story archive / 剧情总览**：世界观、剧情简介、序章、五章正文与关键对白、每章五关、尾声、时间线与人物关系。后续章节无需先通关。
- 战斗简报旁新增 **Stage story / 本关剧情**：完整显示对应关卡提纲及对白，不逐句播放；长文可滚动，关闭按钮、Esc 与安卓返回键可关闭。读取期间模拟与角色动画冻结，关闭保留原暂停状态，背景卡片与战场不能穿透点击。
- 新存档默认英文；设置中切换两语会同步切换阅读正文。已有存档保留原语言选择。
- 使用用户新提供的 `cdaad86f-B_appicon_512.png`：原 PNG 保留为主图标，安卓自适应图标加安全留边，Mac 重新生成 ICNS。

## 内容与来源

78 份原稿逐文件归档并核对 SHA256。中文 18 篇个人故事、五章正文和逐关记录与原文导入结果一致。设定文稿的绘制指令、编写标签与编辑依据留在源稿，不进入玩家正文。逐关提纲配有为 demo 新写的三句交流，共 75 句；源稿的章节、首领前后与入队对白也完整附入。译文来源、编辑范围及重建方式见 [内容维护记录](NARRATIVE_CONTENT.md)。

## 验证

- `tests/archive_flow_results.json`：434 项通过，36 份角色语言组合、全部阅读入口、正文滚动、触摸与滚轮、返回关闭、无解锁副作用、冻结与暂停恢复、无点击穿透。
- `tests/wide_layout_flow_results.json`：82 项通过，16:9、20:9、4:3 的地图、边缘部署和简报恢复。
- `tests/input_flow_results.json`：57 项通过，已有部署与输入回归。
- `docs/narrative-content-validation.json`：78 份原稿哈希与正文完整性、18 人／五章／25 关、英文无中文残留、离线重建验证。
- `delivery/android/build-report.json`：实际 APK 的签名、旧版更新兼容性、版本、架构、16 KB 对齐、全包 CRC、立绘动画和双语档案资源。
- `delivery/macos/build-report.json` 与 `headless-smoke.log`：实际签名 App 的打包资源与运行检查。
- `docs/packaged-reader-validation-1.4.0.json`：打包后的 Mac 应用实际渲染检查，9 项通过，涵盖双语阅读、滚动、关卡对白、战斗冻结及关闭恢复。
- `docs/android/icon-validation-1.4.0.json`、`docs/macos-package-validation-1.4.0.json`：实际安装包图标、Mac ZIP CRC 和最终版本核对。

实际渲染截图：`docs/screenshots/v140-*.png`。GUI 检查运行在这台 Mac 上并使用隔离存档；没有宣称完成本版安卓实体机验收。英文是经过校对的 demo 译文，尚非专业文学本地化定稿。

## 安装

安卓：`delivery/android/SylvaRune-TD-1.4.0-Android.apk`，`1.4.0-test.1` / `1004000`。与 1.3.1 保持包名与签名，直接覆盖更新，勿先卸载。

Mac：`delivery/macos/SylvaRune TD Preview.app`，1.4.0 / build 8，当前 Intel Mac 的离线自包含应用。同目录提供便携 ZIP。
