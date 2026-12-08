# SylvaRune TD 美术运行接口 · 1.3.0

当前角色和怪物资源来自用户提供的“最终交付包”。来源、完整 ID 映射、源图集与逐帧差异及审计结果见 [DELIVERED_ART.md](DELIVERED_ART.md)。本文件约定运行时读取方式；历史 `assets/art`、`assets/hd` 单位素材的六列图集规则不再适用于当前人物。

## 当前人物资源

`assets/delivered/manifest.json` 按 `characters` / `enemies` 和单位 ID 索引。必须保留阵营命名空间：我方 D1 与敌方 D1 是不同单位。

| 路径或字段 | 用途 |
|---|---|
| `assets/delivered/{characters,enemies}/{ID}/portrait.png` | 原尺寸透明全身立绘；原文件逐字节复制 |
| 同目录 `shadow.png`（我方） | 与立绘同画布的独立影层 |
| 同目录 `card.png` | 256px 内最近邻裁剪头像，供小卡片使用 |
| 同目录 `preview.png` | 交付 idle/south/01 原样复制的单帧预览 |
| 同目录 `animations.json` | 状态图集路径、帧数、方向、pivot、fps 与时长 |
| manifest `portrait_bounds`、`card_region` | 均为 `[x,y,w,h]`，用于构图或生成头像 |

立绘按内容 bounds 保持比例展示，卡片直接读取 `card.png`。原始立绘不被头像裁剪覆盖。G4 风筝袭兵使用单独裁剪范围，保留头脸与主体辨识度。

## 战斗图集

每格 **96×128px**，足底 pivot 为 **(48,116)**。四行依次为 **south / west / east / north**。游戏逻辑方向 **east / south / west / north** 对应图集行 **[2,0,1,3]**；不从文件名推断方向。

| 动作 | 每方向帧数 | 时长（秒） | 备注 |
|---|---:|---:|---|
| idle | 6 | 1.5 | 循环 |
| walk | 8 | 0.8 | 循环 |
| attack | 16 | 0.65 | 播放完整动作 |
| skill | 12 | 1.0 | 我方有独立图集；敌方请求此状态时回退 attack |
| hurt | 4 | 0.2 | 播放完整动作 |
| death | 6 | 0.7 | 播完后结束 |

表格描述当前交付数据，代码仍读取各状态的元数据。`duration` 为时长依据，`fps=frames/duration`；`source_fps` 保留源文件建议值。原 attack 的 15.4fps 与 16帧/0.65秒冲突，因此运行按时长归一化。暂停冻结动画时间，2×同步加速。技能姿势在持续期间优先于普通攻击；战场、拖拽预览和死亡使用同一采样接口。

PNG 使用无损导入、无 mipmap、无缩小、无 alpha-border 修补，运行采样为 **Nearest**。立绘纹理的 Nearest 设置不改变手机界面字体过滤。换关或切换界面会释放相应人物纹理缓存，避免长期保留上一章节的大图。

## 场景与历史素材

25 张逐关 Blender 预渲染背景仍在 `assets/hd` 的场景路径中。沼泽水波、气泡、雾、攻击和技能效果由运行时绘制，未改为完整实时 3D 场景。

`assets/art` 的旧瓦片、地图装饰与图标接口仍可供场景使用：地图瓦片 48×48px、逻辑地面 48×36px，装饰 96×128px；app-icon 为 1024×1024px。旧人物 `assets/art/{characters,enemies,portraits}` 与 `assets/hd/{characters,enemies,portraits}` 仅留作源码历史，导出时排除。旧来源见 `tools/generate_art.py`、`tools/generate_art_v2.py` 及历史 manifest；不要把旧图集规格应用到新人物。
