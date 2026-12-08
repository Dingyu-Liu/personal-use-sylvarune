"""Validate owned models, route/high visibility and GLB round trip in headless Blender."""
import bpy,json,sys,struct
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
data=json.loads((ROOT/'data/design.json').read_text())
results=[]
for mapid in ['forest','marsh']:
    directory=ROOT/'art_source/blender'/mapid
    bpy.ops.wm.open_mainfile(filepath=str(directory/(mapid+'.blend')))
    mp=next(m for m in data['maps'] if m['id']==mapid)
    route=set()
    for rr in mp['routes'].values():
        for a,b in zip(rr,rr[1:]):
            n=abs(b[0]-a[0])+abs(b[1]-a[1]);dx=(b[0]>a[0])-(b[0]<a[0]);dy=(b[1]>a[1])-(b[1]<a[1])
            route|={(a[0]+i*dx,a[1]+i*dy) for i in range(n+1)}
    cam=bpy.context.scene.camera
    back=(cam.rotation_euler.to_matrix()@Vector((0,0,1))).normalized()
    deps=bpy.context.evaluated_depsgraph_get()
    hits=[];bad=[]
    for kind,points,height in [('route',route,.07 if mapid=='forest' else .095),('high',mp['high'],.245)]:
        for x,y in sorted(points):
            # Use ground-projected centers for paths; raised top for deployment.
            zz=height if kind=='high' else 0
            p=Vector((x,-y,zz))
            ok,loc,normal,index,obj,matrix=bpy.context.scene.ray_cast(deps,p+back*50,-back,distance=100)
            name=obj.name if ok else None
            hit={'kind':kind,'tile':[x,y],'first_object':name,'hit_z':loc.z if ok else None}
            allowed=('Deployment_','Platform_') if kind=='high' else ('Trail_','Forest_trail','Timber_route','Bog_tile','Iron_nails','Woodgrain','Walkway_')
            hit['visible']=ok and name.startswith(allowed)
            hits.append(hit)
            if not hit['visible']:bad.append(hit)
    png=ROOT/'assets/hd/maps'/mapid/'background.png'
    image=bpy.data.images.load(str(png),check_existing=False)
    dims=list(image.size);channels=image.channels
    projection=json.loads((directory/'projection_validation.json').read_text())
    result={'map':mapid,'render_dimensions':dims,'channels':channels,'camera_max_error_px':projection['max_error_px'],'route_and_high_centers_checked':len(hits),'occluded_centers':bad,'visibility_checks':hits}
    # GLB syntax and actual importer round trip.
    blob=(directory/(mapid+'.glb')).read_bytes();magic,version,length=struct.unpack('<4sII',blob[:12]);result['glb_header']={'magic':magic.decode(),'version':version,'bytes':length,'actual_bytes':len(blob)}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(directory/(mapid+'.glb')))
    result['glb_imported_mesh_objects']=len([o for o in bpy.context.scene.objects if o.type=='MESH'])
    result['passed']=dims==[960,550] and channels==4 and not bad and result['glb_imported_mesh_objects']>0 and version==2 and length==len(blob)
    (directory/'asset_validation.json').write_text(json.dumps(result,indent=2))
    results.append({k:v for k,v in result.items() if k!='visibility_checks'})
print('VALIDATION_RESULTS',json.dumps(results,indent=2),flush=True)
if not all(r['passed'] for r in results):raise RuntimeError('Asset validation failed; inspect asset_validation.json')
