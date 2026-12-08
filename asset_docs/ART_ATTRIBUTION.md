# Artwork source and rights

## Current 1.1 assets

The character assets in `assets/hd/characters`, `assets/hd/enemies` and their aliases were created for this project with original Python/Pillow drawing code in `tools/generate_art_v2.py`. The current delivery contains 18 heroes, 35 enemy types, 283 animation sheets, 9,344 frame cells, 18 independent 512×768 full-body portraits and 90 expressions. The 533 PNG exports and their SHA-256 hashes are recorded in `art_source/v2/asset_manifest_v2.json`; mechanical QA is recorded in `delivery-qa.json` and `frame-qa.json` in that directory.

Portraits use their own adult-proportion drawing pass; UI busts are crops of those portraits. They are not enlarged battle sprites. Combat sprites are independently drawn at 96×128, with articulated poses and four separately rendered directional rows. Genuine named transparent PNG layers, identity specifications and palettes are delivered under `art_source/v2/characters`.

Five original Blender dioramas supply the fixed-camera backgrounds in `assets/hd/maps`. Two independent modeling workers used separate headless Blender 4.5.17 LTS processes. Native `.blend` scenes, `.glb` geometry exports, deterministic generators and validation reports are delivered under `art_source/blender`. These backgrounds use original procedural geometry and materials, not downloaded models. Blender's offline CPU Cycles output is combined with runtime 2D characters and effects; the game does not render the supplied 3D scenes in real time.

The six supplied user JPGs and canonical character document are retained under `art_source/references` for design reference. They are not original project artwork and this delivery does not grant rights to redistribute them independently. No pixels, characters or game sprites were extracted from them for runtime use. No GPT Image or other image-generation service was used. Prepared future image-generation prompts are source documentation, not generated assets.

The original project drawing/modeling code and generated exports are delivered together for editing and distribution as part of this project. Pillow and Blender are production tools; they are not included in the runtime application. Font, audio and engine licenses are documented separately.

## Production limits

The art direction is Japanese anime fine pixel art, guided by the user's character identities, anatomy, costume and handedness requirements. Current output remains procedural demo artwork and does not claim the craft quality of the supplied professional illustrations. Subtle anatomy, material perspective, small scars, stitches and every hand gesture still need dedicated refinement. Beast/slime death uses nearest-neighbor body-region compression in some assets, and some enemy costume overlays have limited motion. Mechanical checks for complete frames and clear borders do not certify final visual quality.

## Legacy assets

`asset_docs/art_manifest.json` describes the original 570 PNG exports from `tools/generate_art.py`; it is a historical manifest, not the current 1.1 artwork total. Those assets remain available as legacy/fallback resources. Their original procedural source is preserved. The new runtime character assets and independent portraits are described above and take precedence.


## 1.2 stage environments

The new release keeps all character assets unchanged. Twenty additional original Blender stage scenes were authored by a modeling subagent in its own headless process. The five chapter opening scenes reuse their matching original source. All 25 stage backgrounds and per-stage .blend/.glb sources are under assets/hd/levels and art_source/blender/levels. They contain no Tripo or downloaded third-party model output. Each variant follows data/level_maps.json. 918 gameplay-center ray checks and 25 distinct background hashes are recorded in art_source/blender/levels/output_qa.json.
