"""Set portable render destinations on delivered native Blender sources."""
import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for mapid in ['cave','grave','rift']:
    path=ROOT/'art_source/blender/sim'/(mapid+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.scene.render.filepath='//../../../assets/hd/maps/'+mapid+'/background.png'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    print('SIM_NATIVE_FINALIZED',mapid,flush=True)
