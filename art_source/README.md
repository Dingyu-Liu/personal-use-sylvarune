# Rebuildable artwork source

The current direction is **Japanese anime fine pixel art / 日系二次元精细像素风**. The canonical character supplement and six user references are retained in `references`; the direction lock is in `../docs/research/ART_DIRECTION_LOCK.md`. Runtime sprites and backgrounds are original procedural artwork. No GPT Image service was used.

## Current characters and portraits

`../tools/generate_art_v2.py` creates the 1.1 character assets under `../assets/hd`. Combat sprites are drawn at native 96×128, with floor pivot (48,116). Directions occupy rows south, west, east, north. State columns: idle 6, walk 8, attack 16, skill 12, hurt 4, death 6; enemies omit skill. Read each `animations.json` when replacing assets.

The 512×768 full-body portraits use a separate adult-proportion drawing pass. UI busts and five expressions per hero derive from this portrait pass, not enlarged combat art. `v2/characters/<ID>` contains actual transparent PNG layers, identity/handedness data, palettes, character briefs and front/left/back reference drawings. Geometry and pose controls are editable in the Python source; no fake layered-editor files are supplied.

From the project root, with Python and Pillow:

```sh
python3 tools/generate_art_v2.py --all
python3 tools/audit_art_v2.py
```

For one hero, use `--heroes A1`; for enemies, use `--enemies`. Keep IDs, cell dimensions, pivots and per-sheet metadata consistent with the runtime interface. `v2/ART_V2_INTERFACE.md` documents outputs and limits. `v2/delivery-qa.json`, `v2/frame-qa.json` and `v2/asset_manifest_v2.json` cover all 18 heroes and 35 enemies, including incremental builds.

Current assets are a procedural iteration, below the professional quality of the user's fine anime pixel references. In particular, some beast/slime death frames compress the body region and some secondary enemy costume elements have limited movement. Source completeness and frame checks do not establish final art acceptance.

## Blender environments

`blender` contains the five original fixed-camera dioramas. Forest/marsh sources live in their own subdirectories; cave/grave/rift sources live in `blender/sim`. Each map includes `.blend` and `.glb` files plus a runtime 960×550 PNG in `../assets/hd/maps/<map>/background.png`.

Two modeling workers used independent headless Blender 4.5.17 LTS processes. To rebuild from the project root:

```sh
../.toolchain/Blender.app/Contents/MacOS/Blender --background --threads 4 --python art_source/blender/generate_forest_marsh.py -- forest marsh
../.toolchain/Blender.app/Contents/MacOS/Blender --background --threads 4 --python art_source/blender/build_sim_environments.py -- --maps cave grave rift --samples 24
```

See `blender/engine_handoff.md` and `blender/sim_handoff.md` for scene content, camera coordinates, projection tests and reproduction checks. The `.blend` files preserve procedural materials and area lighting; glTF exports preserve mesh geometry and supported PBR data but not every Blender-specific shader or light.

Runtime uses these prerendered backgrounds with 2D actors and animated swamp/combat effects. It does not load the complete 3D scenes for real-time rendering.

## Legacy artwork

`../tools/generate_art.py` and its 570-image historical manifest remain available for the first demo's fallback resources. That generator used 48×64 combat drawings exported at 2×. These dimensions and enlarged portraits do not describe the current v2 character assets. Rebuilding the old generator does not replace the v2 pipeline.

`imagegen_prompts` holds 18 prepared prompts for a possible future image-generation pass; no generated images are claimed or required to run this release. User reference media retain their original rights and are not runtime assets; see `../asset_docs/ART_ATTRIBUTION.md`.
