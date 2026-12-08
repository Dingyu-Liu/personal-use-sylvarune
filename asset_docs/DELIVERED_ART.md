# 用户交付美术接入记录（2026-12-04）

来源为用户提供的 `/Users/edy/Desktop/最终交付包`。源目录只读，没有运行包内可选脚本。

已逐一核对设计数据的 18 名角色、35 种敌人和两侧独立 ID；例如我方 D1 与敌方 D1 分目录管理，不会串图。

## 运行资源

- `assets/delivered/manifest.json`：两侧单位索引及立绘 bounds、头像裁剪区。
- `assets/delivered/{characters,enemies}/{ID}/portrait.png`：原尺寸透明全身立绘，源文件逐字节复制。
- 同目录 `card.png`：按 card_region 生成的 256px 内最近邻头像派生，可供小卡片省内存；原画不变。
- 同目录 `preview.png`：源 idle/south/01.png 原样复制；所有动画使用原交付图集，不运行逐帧目录。
- 同目录 `animations.json`：保留状态、帧数、方向、pivot，路径换为本机游戏 res://；source_fps 保留原建议值。
- 我方另有 `shadow.png`，原影层与立绘同画布。
- PNG 导入固定 lossless（compress/mode=0）、无 mipmap、无缩小、无 alpha 修补；运行时使用 Nearest。

## 核验与已知差异

- 283 张图集全部尺寸正确，所有 9,344 格及其源单帧均有内容、alpha 为 0/255，frameFiles 顺序和路径逐一验证。
- 图集与单帧按可见 RGBA 全比对：4,900 格全等，4,444 格有差异；采用交付原图集，没有对角色轮廓再加工。共享不透明像素 RGB 差异总数：2,814,601。
- 包中说明的 3,960/6,020 张“逐帧”包含关键姿势数量；真正被元数据引用且运行的角色 3,744 格、敌人 5,600 格，总计 9,344。
- attack 建议 fps=15.4 与 16 帧、duration=.65 冲突。按原 duration 保持战斗表现节奏，运行 fps=16/.65；原 JSON 和 source_fps 均保留。
- 包内文档已披露个别孤立碎屑。本次不修改原画细节，保留来源和审计。
- `art_source/delivered/documents/` 保存五份原说明，`metadata/` 保存 53 份原 JSON，`audit-report.json` 记录所有被引用源文件哈希与逐动作比对结果。

## 角色映射

| 阵营 | ID | 美术代号 | 游戏名 | 来源立绘 |
|---|---|---|---|---|
| characters | A1 | Gale | 岚翎·逐风羽 | `01_角色立绘/立绘/A1_Gale_岚翎·逐风羽.png` |
| characters | A2 | Cinder | 烬弦·赤栎 | `01_角色立绘/立绘/A2_Cinder_烬弦·赤栎.png` |
| characters | A3 | Frost | 霜哨·北枝 | `01_角色立绘/立绘/A3_Frost_霜哨·北枝.png` |
| characters | F1 | Ember | 绯榛·余烬灯 | `01_角色立绘/立绘/F1_Ember_绯榛·余烬灯.png` |
| characters | F2 | Rain | 伊澜·雨织 | `01_角色立绘/立绘/F2_Rain_伊澜·雨织.png` |
| characters | F3 | Volt | 赫兹·雷枝 | `01_角色立绘/立绘/F3_Volt_赫兹·雷枝.png` |
| characters | D1 | Flint | 柏盾·铜根 | `01_角色立绘/立绘/D1_Flint_柏盾·铜根.png` |
| characters | D2 | Aegis | 洛桑·青誓 | `01_角色立绘/立绘/D2_Aegis_洛桑·青誓.png` |
| characters | D3 | Cairn | 格罗·山魂 | `01_角色立绘/立绘/D3_Cairn_格罗·山魂.png` |
| characters | W1 | Fang | 芬牙·林行 | `01_角色立绘/立绘/W1_Fang_芬牙·林行.png` |
| characters | W2 | Forge | 焰斧·赤砧 | `01_角色立绘/立绘/W2_Forge_焰斧·赤砧.png` |
| characters | W3 | Kestrel | 瑟芙·长空誓 | `01_角色立绘/立绘/W3_Kestrel_瑟芙·长空誓.png` |
| characters | H1 | Willow | 艾露·叶脉 | `01_角色立绘/立绘/H1_Willow_艾露·叶脉.png` |
| characters | H2 | Clover | 芙铃·狐药师 | `01_角色立绘/立绘/H2_Clover_芙铃·狐药师.png` |
| characters | H3 | Beacon | 奥林·晨烛 | `01_角色立绘/立绘/H3_Beacon_奥林·晨烛.png` |
| characters | S1 | Chime | 绮萝·风语 | `01_角色立绘/立绘/S1_Chime_绮萝·风语.png` |
| characters | S2 | Rowan | 莫苔·符根 | `01_角色立绘/立绘/S2_Rowan_莫苔·符根.png` |
| characters | S3 | Astra | 维娅·星律 | `01_角色立绘/立绘/S3_Astra_维娅·星律.png` |
| enemies | G1 | Cave_Knifeman | 洞穴短刀兵 | `04_怪物立绘/Cave_Knifeman.png` |
| enemies | G2 | Sling_Hunter | 投石猎手 | `04_怪物立绘/Sling_Hunter.png` |
| enemies | G3 | Ironplate_Heavy | 铁板重兵 | `04_怪物立绘/Ironplate_Heavy.png` |
| enemies | G4 | Kite_Raider | 风筝袭兵 | `04_怪物立绘/Kite_Raider.png` |
| enemies | G5 | Rocksplit_Demolitionist | 裂岩爆破手 | `04_怪物立绘/Rocksplit_Demolitionist.png` |
| enemies | G6 | Mine_Banner_Captain | 矿道军旗长 | `04_怪物立绘/Mine_Banner_Captain.png` |
| enemies | G7 | Grum_Delver_King | 格鲁姆·掘王 | `04_怪物立绘/Grum_Delver_King.png` |
| enemies | L1 | Mossmud_Slime | 苔泥史莱姆 | `04_怪物立绘/Mossmud_Slime.png` |
| enemies | L2 | Acid_Spitter | 酸液喷吐者 | `04_怪物立绘/Acid_Spitter.png` |
| enemies | L3 | Crystal_Shell | 结晶厚壳体 | `04_怪物立绘/Crystal_Shell.png` |
| enemies | L4 | Floating_Bubble | 浮泡游体 | `04_怪物立绘/Floating_Bubble.png` |
| enemies | L5 | Rot_Tide_Amalgam | 腐潮聚合体 | `04_怪物立绘/Rot_Tide_Amalgam.png` |
| enemies | L6 | Prism_Matriarch | 棱镜母体 | `04_怪物立绘/Prism_Matriarch.png` |
| enemies | L7 | Marshcrown_Mother_of_a_Thousand_Drops | 沼冠·千滴之母 | `04_怪物立绘/Marshcrown_Mother_of_a_Thousand_Drops.png` |
| enemies | Wf1 | Miasmafang_Wolf | 瘴牙森狼 | `04_怪物立绘/Miasmafang_Wolf.png` |
| enemies | Wf2 | Thornspear_Hunter | 棘矛狼猎 | `04_怪物立绘/Thornspear_Hunter.png` |
| enemies | Wf3 | Ironmane_Charger | 铁鬃突击狼 | `04_怪物立绘/Ironmane_Charger.png` |
| enemies | Wf4 | Nightwing_Owlwolf | 夜翼鸮狼 | `04_怪物立绘/Nightwing_Owlwolf.png` |
| enemies | Wf5 | Shadowstep_Headhunter | 影步猎首 | `04_怪物立绘/Shadowstep_Headhunter.png` |
| enemies | Wf6 | Moonhowl_Shaman | 月嗥祭猎 | `04_怪物立绘/Moonhowl_Shaman.png` |
| enemies | Wf7 | Fenrik_Eclipse_King | 芬里克·蚀月王 | `04_怪物立绘/Fenrik_Eclipse_King.png` |
| enemies | P1 | Wandering_Wraith | 游荡怨魂 | `04_怪物立绘/Wandering_Wraith.png` |
| enemies | P2 | Gravelamp_Soulguide | 墓灯引魂者 | `04_怪物立绘/Gravelamp_Soulguide.png` |
| enemies | P3 | Armored_Tombguard | 铠墓守卫 | `04_怪物立绘/Armored_Tombguard.png` |
| enemies | P4 | Soulferry_Raven | 渡魂夜鸦 | `04_怪物立绘/Soulferry_Raven.png` |
| enemies | P5 | Silent_Lamplord | 缄默执灯官 | `04_怪物立绘/Silent_Lamplord.png` |
| enemies | P6 | Brokenstone_Reaper | 断碑收割者 | `04_怪物立绘/Brokenstone_Reaper.png` |
| enemies | P7 | Morvina_Cemetery_Queen | 莫尔维娜·墓园女王 | `04_怪物立绘/Morvina_Cemetery_Queen.png` |
| enemies | D1 | Riftblade_Soldier | 魔界裂刃兵 | `04_怪物立绘/Riftblade_Soldier.png` |
| enemies | D2 | Ember_Chanter | 烬术咏者 | `04_怪物立绘/Ember_Chanter.png` |
| enemies | D3 | Obsidian_Sentinel | 黑曜禁卫 | `04_怪物立绘/Obsidian_Sentinel.png` |
| enemies | D4 | Riftsky_Fiend | 裂空翼魔 | `04_怪物立绘/Riftsky_Fiend.png` |
| enemies | D5 | Calamityflame_Warlord | 灾火督军 | `04_怪物立绘/Calamityflame_Warlord.png` |
| enemies | D6 | Voidrealm_Priest | 虚界祷师 | `04_怪物立绘/Voidrealm_Priest.png` |
| enemies | D7 | Vessalon_Duskroot_Demon_King | 维萨隆·黯根魔王 | `04_怪物立绘/Vessalon_Duskroot_Demon_King.png` |

## 重建

`tools/import_delivered_art.py --source /Users/edy/Desktop/最终交付包`（需要 Pillow、NumPy）。
头像裁剪为 manifest 的 card_region，不改变源立绘；初始规则取主体上半部，软体与横向兽体使用整体，游戏侧可按目视结果调整。
