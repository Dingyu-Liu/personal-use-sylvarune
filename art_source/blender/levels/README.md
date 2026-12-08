# Campaign environment variants — 1.2

All 25 campaign stages have a matching, fixed-camera Blender render in `assets/hd/levels/<stage-id>/background.png`. The five chapter opening stages retain their exact previously validated layout and copy its original scene/render. The other twenty stage scenes are generated from `data/level_maps.json`: their roads, raised deployment platforms, device positions and protected core locations follow the gameplay data. The five chapter palettes and visual motifs stay consistent.

`build_level_scenes.py` runs in an independent headless Blender 4.5.17 LTS process. It reuses the project's original efficient mesh primitives from `../generate_forest_marsh.py`, adds chapter-specific mine supports/carts/crystals, cemetery crypts/graves, basalt/throne props and conservatively places decorations outside the projected gameplay cells. It never edits gameplay data or character assets. The stage generator supplies a separate seed to each level so the low cover and landmarks also vary.

Original `scene.blend` and embedded `scene.glb` are stored per stage. Cycles CPU uses four threads, 16 denoised samples and the existing 960×550 orthographic projection. The unchanged opening scenes retain their previous sample count. Runtime receives only pre-rendered backgrounds; route lines, cores, characters, dynamic bog effects and UI remain live Godot elements. No remote generation service or downloaded model assets were used.

The geometry sources remain editable. glTF preserves the geometry and base PBR materials; the .blend is the authoritative reproduction source for lights and Cycles output. `finalize_sources.py` rewrites all render destinations relative to each saved .blend so the complete source tree can be moved.

## Reproduce

From the demo directory, with Blender installed at the existing project toolchain:

```sh
'../.toolchain/Blender.app/Contents/MacOS/Blender' --background --threads 4 --python art_source/blender/levels/build_level_scenes.py -- --samples 16 --force
'../.toolchain/Blender.app/Contents/MacOS/Blender' --background --threads 4 --python art_source/blender/levels/finalize_sources.py
python3 art_source/blender/levels/audit_outputs.py
```

The final audit needs Pillow. It validates every PNG, distinct render hashes, GLB headers/embedded buffers, native scene presence and recorded tile-center camera rays. `all-levels-contact.png` is a 25-stage visual overview, `output_qa.json` the artifact audit, and each stage's `validation.json` records rendering and projection evidence. These checks establish asset alignment and source integrity; the root agent owns integrated gameplay, UI and package validation.
