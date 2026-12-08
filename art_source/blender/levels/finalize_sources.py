"""Make every level .blend render destination portable without re-rendering."""
import bpy, json, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
reports=[]
for p in sorted((ROOT/'art_source/blender/levels').glob('*/scene.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(p))
    sid=p.parent.name; scene=bpy.context.scene
    target=ROOT/'assets/hd/levels'/sid/'background.png'
    scene.render.filepath='//'+os.path.relpath(target,p.parent)
    scene['layout_id']=sid;scene['layout_source']='data/level_maps.json'
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(p))
    reports.append({'layout_id':sid,'relative_render_path':scene.render.filepath})
(ROOT/'art_source/blender/levels/source_portability.json').write_text(json.dumps(reports,indent=2))
print('PORTABLE_SOURCES',len(reports),flush=True)
