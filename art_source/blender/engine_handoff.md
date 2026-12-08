# Forest / marsh — final environment handoff

**Status: COMPLETE, 2026-12-02.** Both original procedural dioramas are modeled, exported, rendered, visually inspected and validated. This agent owned forest/marsh assets and its generator only. main.gd, battle_view.gd, UI and cave/grave/rift assets were not edited.

## Ready for integration

| Map | Render | Blender source | GLB source |
| --- | --- | --- | --- |
| Forest | [background.png](../../assets/hd/maps/forest/background.png) | [forest.blend](forest/forest.blend) | [forest.glb](forest/forest.glb) |
| Marsh | [background.png](../../assets/hd/maps/marsh/background.png) | [marsh.blend](marsh/marsh.blend) | [marsh.glb](marsh/marsh.glb) |

The PNG link targets above are relative to this handoff; canonical project paths are `assets/hd/maps/forest/background.png` and `assets/hd/maps/marsh/background.png`.

Generator: [generate_forest_marsh.py](generate_forest_marsh.py). All meshes and materials are generated from original deterministic geometry. No downloaded models, proprietary game assets, image-generation outputs or external bitmap dependencies are used.

Forest: mossy masonry roads, nine stone deployment platforms, eight rooted trees with branch/canopy/leaf geometry, ferns, rocks, mushrooms, cut logs, a ruined retaining wall, and warm environment lanterns. The three design-data mechanic lanterns are modeled dim; the integration team can add their interactive lit state.

Marsh: timber roads with individual planks, woodgrain, nails and piles; nine raised timber deployment platforms; **all five design-data bog squares have visible shallow water and muddy shore geometry**; six additional off-route pools, reeds/cattails, rooted cypress, hanging moss, logs, a small abandoned landing, and warm lanterns. The route has ample dry blocking positions. Root owns animated water ripples and game overlays.

## Exact render contract

- Both final PNGs: **960×550, RGBA**, opaque charcoal/teal world and floor. No baked actors, labels, UI or tactical overlays.
- Background origin in game: `(40,145)`.
- Ground tile center inside PNG: `(30 + 60*x, 45 + 44*y)`; game center: `(70 + 60*x, 190 + 44*y)`.
- Blender logical coordinate: `(x,-y,0)`. Deployment cap top Z is **0.245**, approximately ten screen pixels above ground.
- Camera: orthographic scale 16; target `(7.5,-5.227272727,0)`; computed elevation `asin(44/60)`, about **47.167 degrees**. No horizontal shear.
- Independent headless Blender **4.5.17 LTS**, CPU Cycles, four threads, denoising. Proofs used 24 samples; final files use **64 samples**.
- Detailed camera checks: [forest projection](forest/projection_validation.json), [marsh projection](marsh/projection_validation.json). Maximum projection error: **0.000154 px**.

## Verification actually completed

Both final PNGs were opened and visually inspected after the 64-sample render. Forest roads and all raised tiles are readable; the left tree was moved to free the nearby platform. Marsh bog water was corrected to sit above the ground without a covering underframe, then re-rendered and inspected.

| Check | Forest | Marsh |
| --- | ---: | ---: |
| Unique route cells | 36 | 39 |
| Raised deployment cells | 9 | 9 |
| Route/high center rays tested | 45 | 48 |
| Unexpected occluders at those centers | 0 | 0 |
| Mesh objects | 52 | 65 |
| Mesh vertices | 62,256 | 41,865 |
| GLB bytes | 4,816,180 | 3,670,188 |
| PNG bytes | 881,540 | 893,914 |

The center-ray check is supplemented by visual inspection; it is not a claim that every possible future sprite extent has been tested. Keep tall actors and runtime decoration layering in mind during integration.

Each GLB passed a glTF 2.0 header/length check and a real import into an empty Blender scene. An **isolated Godot 4.5.1 headless project** then imported both GLBs/PNGs, instantiated both PackedScenes and loaded both 960×550 Texture2D resources. Its temporary directory was removed. The shared game's scene/import cache was not touched by that check. This confirms import/resource compatibility; it is not a GPU performance benchmark or final battle-view screenshot.

Evidence:
- [forest asset validation](forest/asset_validation.json)
- [marsh asset validation](marsh/asset_validation.json)
- [Godot asset validation](godot_asset_validation.json)
- [Blender render log](engine_render.log)
- [Blender validation log](engine_validation.log)
- [Godot import log](engine_godot_import.log)

## Reproduce

Run from project root:

```sh
../.toolchain/Blender.app/Contents/MacOS/Blender --background --threads 4 --python art_source/blender/generate_forest_marsh.py -- forest marsh
../.toolchain/Blender.app/Contents/MacOS/Blender --background --threads 4 --python art_source/blender/validate_forest_marsh.py
python3 art_source/blender/godot_check_forest_marsh.py
```

The generator only accepts forest and marsh identifiers. It reads routes, raised cells and special cells directly from `data/design.json` and saves a `.blend`, `.glb`, projection JSON and final PNG for each map.

## Research handoff

Full findings with primary-source citations and limitations: [rendering_research.md](../../docs/research/rendering_research.md).

Official SQUARE ENIX pages define HD-2D as pixel art combined with 3DCG; OCTOPATH II highlights finer pixel art and camera work, and TRIANGLE STRATEGY establishes the tactical-game application. These are verified official concept/production-credit sources, not internal shader/pipeline documentation. Blocked/unavailable interview pages were not used as evidence.

Godot 4.5's official versioned docs support Compatibility/OpenGL on Intel/x86_64 macOS, subject to GPU requirements. This host is x86_64 macOS 15.7.9 and the game currently selects `gl_compatibility`. Compatibility has glow, tonemapping and basic fog in 4.5, but lacks volumetric fog, SSAO/SSR, depth of field, 2D HDR and RenderingDevice/CompositorEffects. The offline Cycles background avoids requiring those runtime effects. The `.blend`/`.glb` retain the geometry; the PNG is a fixed flattened projection, so camera movement or foreground occlusion would require coordinated integration work.

## Saved progress checkpoints

1. Read ENGINE_TASK.md and INTERFACE.md fully; confirmed the installed independent Blender path and design-data coordinates.
2. Created generator and launched first 24-sample forest/marsh renders. Both early previews were saved to their final integration paths.
3. Inspected previews; corrected forest foliage proximity to high tile (2,2), corrected covered special-bog water, and added explicit foliage detail.
4. Re-rendered and inspected revised images; checked camera projection, route/high visibility and GLB round trips.
5. Finished official-source research while rendering; produced final 64-sample images, inspected both, and passed independent Godot import/resource tests.
