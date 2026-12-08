# Stage scene variants — complete

All 25 backgrounds are ready at `assets/hd/levels/<layout_id>/background.png` and can be integrated immediately. Source ownership was respected: no edits to gameplay layout data, main.gd, battle_view.gd or simulation. Runtime paths use stage IDs, while `id` remains the chapter theme.

Twenty distinct scenes were built from the new exact layouts in a separate no-window Blender 4.5.17 LTS process. They use CPU Cycles, four threads and 16 denoised samples. The five chapter opening layouts are unchanged; their validated original renders/.blend/.glb were copied into the per-stage structure. Each of the 25 PNGs has a distinct hash. No actors, core crystal sprite, UI, labels or routes overlays are baked into these backgrounds.

Original editable `.blend` and embedded `.glb` exist for every stage. All 25 .blend files were reopened successfully and saved with relative render destinations; unused orphan geometry/materials were purged. Folder is about 136 MiB including source and logs; runtime stage PNGs total about 19 MiB. Stage source does not require the local absolute root path.

Verification:

- PNG: 25/25, RGBA, 960×550.
- GLB: 25/25 valid v2 headers, embedded buffers and meshes.
- Native Blender source: 25/25 present and reopened by Blender.
- New layouts: 918 camera rays at gameplay road/platform/core centers; no unexpected props occlude those centers.
- Projection maximum below 0.001 pixels.
- Visual review: chapter contact sheet plus full-size cave, swamp, forest, grave and final-rift examples.
- Forest refinement: tall mechanic lantern caps initially overlapped six neighboring gameplay centers in three scenes. Their bases are now low; all four generated forest layouts were re-rendered consistently. The game can draw lit/off dynamic states above those bases.

Files: `build_level_scenes.py`, `finalize_sources.py`, `audit_outputs.py`, `output_qa.json`, `source_portability.json`, `PROGRESS.json`, `all-levels-contact.png` and per-stage `validation.json`.

Godot UI/gameplay integration and packaged application testing remain root-owned. Scene assets have no remote generation dependency and do not claim use of Tripo.
