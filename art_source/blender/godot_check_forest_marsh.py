"""Isolated Godot import smoke test; never imports into the shared game project."""
from pathlib import Path
import tempfile, shutil, subprocess, json
ROOT=Path(__file__).resolve().parents[2]
ENGINE=ROOT.parent/'.toolchain/Godot.app/Contents/MacOS/Godot'
qa=Path(tempfile.mkdtemp(prefix='forest_marsh_godot_'))
(qa/'project.godot').write_text('''config_version=5
[application]
config/name="Forest marsh asset import check"
[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
''')
for mapid in ['forest','marsh']:
    shutil.copy2(ROOT/'art_source/blender'/mapid/(mapid+'.glb'),qa/(mapid+'.glb'))
    shutil.copy2(ROOT/'assets/hd/maps'/mapid/'background.png',qa/(mapid+'.png'))
(qa/'check.gd').write_text('''extends SceneTree
func _initialize():
    var results = []
    var passed = true
    for mapid in ["forest", "marsh"]:
        var model = load("res://%s.glb" % mapid)
        var texture = load("res://%s.png" % mapid)
        var instance = model.instantiate() if model is PackedScene else null
        var ok = instance != null and texture is Texture2D and texture.get_width() == 960 and texture.get_height() == 550
        results.append({"map": mapid, "passed": ok, "width": texture.get_width(), "height": texture.get_height(), "root_children": instance.get_child_count() if instance != null else 0})
        passed = passed and ok
        if instance != null:
            instance.free()
    print("ASSET_CHECK_JSON ", JSON.stringify(results))
    quit(0 if passed else 1)
''')
print('Isolated QA project:',qa,flush=True)
args=[str(ENGINE),'--headless','--path',str(qa),'--rendering-method','gl_compatibility']
r=subprocess.run(args+['--editor','--import'],text=True,capture_output=True,timeout=120)
print(r.stdout,flush=True);print(r.stderr,flush=True)
if r.returncode:raise SystemExit(r.returncode)
r=subprocess.run(args+['--script','res://check.gd'],text=True,capture_output=True,timeout=60)
print(r.stdout,flush=True);print(r.stderr,flush=True)
for line in r.stdout.splitlines():
 if line.startswith('ASSET_CHECK_JSON '):
  results=json.loads(line[len('ASSET_CHECK_JSON '):]);(ROOT/'art_source/blender/godot_asset_validation.json').write_text(json.dumps({'engine':'Godot 4.5.1','mode':'isolated headless import and resource loading; no GPU rendering benchmark','results':results},indent=2))
shutil.rmtree(qa)
raise SystemExit(r.returncode)
