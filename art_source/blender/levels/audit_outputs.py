"""Validate rendered output, layout fingerprints, embedded glTF and source presence."""
from pathlib import Path
import json,hashlib,struct
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'art_source/blender/levels'
layouts=json.loads((ROOT/'data/level_maps.json').read_text());rows=[];errors=[];hashes=set();ray_count=0
allowed=('Trail_','Forest_trail','Deployment_','Platform_','Timber_route','Walkway_','Bog_','Water_','Pool_','Fissure_')
contact=Image.new('RGB',(1600,1050),(10,28,26));draw=ImageDraw.Draw(contact)
for idx,(sid,m) in enumerate(layouts.items()):
    image=ROOT/'assets/hd/levels'/sid/'background.png';folder=OUT/sid
    try:
        im=Image.open(image);im.load()
        if im.size!=(960,550):errors.append([sid,'invalid size',im.size])
        if im.mode!='RGBA':errors.append([sid,'not RGBA',im.mode])
        digest=hashlib.sha256(image.read_bytes()).hexdigest()
        if digest in hashes:errors.append([sid,'duplicate render'])
        hashes.add(digest)
        v=json.loads((folder/'validation.json').read_text())
        for ray in v.get('rays',[]):
            ray_count+=1
            if not ray['first_hit'] or not ray['first_hit'].startswith(allowed):errors.append([sid,'obstructed gameplay center',ray])
        if v.get('max_projection_error_px',0)>.001:errors.append([sid,'bad projection'])
        raw=(folder/'scene.glb').read_bytes();magic,version,length=struct.unpack('<4sII',raw[:12])
        if magic!=b'glTF' or version!=2 or length!=len(raw):errors.append([sid,'invalid GLB header'])
        clen,kind=struct.unpack('<II',raw[12:20]);gltf=json.loads(raw[20:20+clen])
        if not gltf.get('meshes'):errors.append([sid,'no GLB mesh'])
        if any(b.get('uri') for b in gltf.get('buffers',[])):errors.append([sid,'external GLB buffer'])
        if not (folder/'scene.blend').read_bytes()[:7]==b'BLENDER':errors.append([sid,'invalid Blender header'])
        row={'layout_id':sid,'theme':m['id'],'routes':len(m['routes']),'cores':len(m['cores']),'platforms':len(m['high']),'png_sha256':digest,'png_bytes':image.stat().st_size,'blend_bytes':(folder/'scene.blend').stat().st_size,'glb_bytes':len(raw),'camera_error_px':v.get('max_projection_error_px','prior validated source'),'source_reused':v.get('reused_exact_first_stage',False)};rows.append(row)
        thumb=im.convert('RGB').resize((312,179),Image.Resampling.LANCZOS);x=(idx%5)*320+4;y=(idx//5)*210+25
        contact.paste(thumb,(x,y));draw.text((x+4,y-17),sid+'  '+m['id']+'  '+str(len(m['cores']))+' heart(s)',fill=(203,223,189))
    except Exception as ex:errors.append([sid,type(ex).__name__,str(ex)])
contact.save(OUT/'all-levels-contact.png')
report={'status':'passed' if not errors else 'failed','layouts':len(rows),'unique_render_hashes':len(hashes),'new_scene_ray_checks':ray_count,'errors':errors,'assets':rows}
(OUT/'output_qa.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='assets'},indent=2))
if errors:raise SystemExit(1)
