# Character art v2 interface

New art is isolated in `assets/hd/`; legacy assets/art exports remain intact. Generator: `tools/generate_art_v2.py` (Python + Pillow, no image generator service).

## Runtime lookup

- Heroes: `assets/hd/characters/<ID>/idle.png`, `fullbody.png`, `portrait.png`, `{state}_sheet.png`, `animations.json`.
- Enemies: `assets/hd/enemies/<ID>/idle.png`, `{state}_sheet.png`, `animations.json`.
- Hero full-body alias: `assets/hd/portraits/hero_<ID>.png` (512×768, clean transparent background, adult separately posed drawing).
- Hero UI portrait: `characters/<ID>/portrait.png`280×320, reframed from the independent adult drawing. It is NOT enlarged battle art.
- Hero expressions: `face_{neutral,happy,alert,hurt,focus}.png`.
- Runtime idle/fallback aliases: `assets/hd/hero_<ID>.png` and `assets/hd/enemy_<ID>.png`. These are pixel-identical to the corresponding `idle.png` and support the battle view and death fallback paths.

Every combat cell is96×128; fixed floor pivot(48,116); directions are rows0=south,1=west,2=east,3=north. **Column counts changed:** idle6, walk8, attack16, skill12, hurt4, death6. Enemy sheets omit skill. Read animations.json instead of assuming6 columns. Idle6 fps; walk/attack12 fps; other states10 fps. Nearest filtering; no smooth resampling.

## What changed

Art now draws native96×128 characters with layered hair, sclera/iris/eyelid eye clusters, separate skin/cloth/leather/metal ramps, class equipment and anatomical features. The old48×64 sprite is not reused as the source. Shoulder/elbow/hand and hip/knee/foot joints are recomputed for each state: walking alternates knees and feet, bow anticipates/draws/releases, two-handed equipment maintains both grip points, melee uses anticipation/strike/recovery, casting raises forearms, death bends knees and lowers torso. Four rows are independently rendered; no whole-image rotation or horizontal mirror is used to fake direction changes.

The512×768 full-body art uses a separate adult skeleton/pose and rendering pass. Layered transparent PNG source is real, named `art_source/v2/characters/<ID>/layers/{shadow,back,body,head,equipment,light}.png`. Identity and palette are explicit inidentity.json and palette.json; character_brief.md preserves the corresponding canonical section. Front/left/back reference PNGs are separately rendered. Geometric source is editable inPython; no fakeAseprite/PSD filenames.

## Export and verification

Complete roster:18 heroes,35 enemies,283 animation sheets,9,344 frame cells and533 PNG exports including aliases. Every sheet has metadata. All sprite cells are nonempty and keep clear canvas borders; all18 fullbody portraits have clear borders. All90 expression portraits are present, with five distinct images per hero. Every state/direction has more than one distinct frame; this is a mechanical check, not a claim of professional animation quality.

`tools/audit_art_v2.py` scans the complete export, even after incremental builds. It refreshes `delivery-qa.json`, `frame-qa.json` and SHA256 `asset_manifest_v2.json`. The generator calls this full audit after each run; incremental enemy generation does not discard the heroes' QA. Contact sheets are `heroes-overview.png`, `portraits-overview.png`, `enemies-overview.png`. `combat-motion-preview.gif` demonstrates all six states for six classes.

## Reference use and limitations

Six user JPGs were inspected as visual/style instructions, with contact sheet reference-contact.jpg. No pixels or commercial characters were extracted. Character identities and anatomical sides follow the522-line supplemental brief. The artwork remains procedural pixel art: it improves identity correctness, detail and motion but does NOT claim the craft quality of the supplied hand-painted anime examples or full professional production art. Rear/side silhouettes are reconstructed with a limited projection system, so subtle anatomy/material perspective still needs an illustrator's refinement. Small scars, clothing stitch detail and every human hand gesture are not all faithfully resolved at battle scale.

Do not claim GPT Image created these assets. No such tool was available.

Beast/slime death currently collapses the body region through nearest-neighbor row compression, and several secondary enemy costume overlays have limited movement. Those portions need a later dedicated animation pass; humanoid limb animations are articulated. The portraits also use simplified front/side projection rather than fully painted three-quarter anatomy. Do not describe these assets as final professional anime illustrations.
