"""Original chapter-consistent diorama variants from the exact gameplay layouts.
Run Blender --background --threads 4 --python this.py -- --samples 16
Each generated scene is editable; rendering never supplies gameplay geometry.
"""
import bpy, json, math, random, sys, argparse, importlib.util, shutil, time, os
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'art_source/blender/levels'
spec=importlib.util.spec_from_file_location('forest_helpers',ROOT/'art_source/blender/generate_forest_marsh.py')
F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
p=argparse.ArgumentParser();p.add_argument('--samples',type=int,default=16);p.add_argument('--ids',nargs='*');p.add_argument('--force',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
LAYOUTS=json.loads((ROOT/'data/level_maps.json').read_text())
BASE={m['id']:m for m in json.loads((ROOT/'data/design.json').read_text())['maps']}


def recolor(B,key,col,emission=0):
    mat=B.mats[key];mat.diffuse_color=(*col,1)
    bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*col,1)
    if emission:bs.inputs['Emission Color'].default_value=(*col,1);bs.inputs['Emission Strength'].default_value=emission


def chapter_palette(B,theme):
    F.palette(B,theme=='marsh')
    palettes={
      'cave':{'soil':(.085,.11,.10),'earth_edge':(.055,.085,.08),'stone0':(.22,.27,.26),'stone1':(.27,.31,.29),'stone2':(.34,.36,.31),'roadsoil':(.14,.18,.16),'moss1':(.13,.23,.13),'rune':(.37,.58,.43),'stone_dark':(.08,.12,.12)},
      'grave':{'soil':(.10,.14,.15),'earth_edge':(.055,.10,.12),'stone0':(.25,.32,.32),'stone1':(.29,.36,.35),'stone2':(.35,.40,.38),'roadsoil':(.16,.23,.23),'moss1':(.11,.24,.20),'rune':(.30,.50,.43),'stone_dark':(.08,.14,.16)},
      'rift':{'soil':(.105,.09,.13),'earth_edge':(.06,.045,.085),'stone0':(.24,.20,.28),'stone1':(.30,.25,.32),'stone2':(.36,.30,.36),'roadsoil':(.12,.09,.15),'moss1':(.24,.11,.14),'rune':(.53,.28,.18),'stone_dark':(.07,.06,.11),'leaf0':(.16,.07,.13),'leaf1':(.24,.11,.16),'leaf2':(.31,.16,.20)},
    }
    for k,c in palettes.get(theme,{}).items():recolor(B,k,c)
    B.mat('crystal',(.12,.55,.51) if theme=='cave' else (.75,.19,.08),rough=.35,emit=.7)
    B.mat('ghost',(.15,.64,.52),rough=.35,emit=1.5)
    B.mat('ember',(.85,.14,.025),rough=.45,emit=2)
    B.mat('bone',(.42,.45,.39));B.mat('gold',(.49,.34,.16),metal=.4)


def expanded(m):
    cells=set()
    for route in m['routes'].values():cells|=F.cells_along(route)
    return cells


def crystal(B,x,y,s=.6,z=0):
    for j in range(3):
        ang=j*2.1; h=s*B.rng.uniform(.65,1.2); rad=s*B.rng.uniform(.13,.19)
        xx=x+math.cos(ang)*s*.20;yy=-y+math.sin(ang)*s*.20
        B.rod('Mineral_crystals',(xx,yy,z),(xx+.06,yy+.03,z+h),rad,0,'crystal',5)
        B.blob('Mineral_feet',(xx,yy,z+.035),(rad*1.2,rad*1.1,.08),'stone_dark')


def rocks(B,x,y,s=.7):
    for j in range(4):
        xx=x+B.rng.uniform(-s*.3,s*.3);yy=-y+B.rng.uniform(-s*.3,s*.3);r=s*B.rng.uniform(.25,.52)
        B.blob('Rock_strata',(xx,yy,r*.45),(r,r*.72,r*.74),B.rng.choice(['stone0','stone1','stone_dark']),B.rng.random()*6)
        if j==0:B.blob('Rock_moss',(xx,yy,r*.92),(r*.8,r*.6,.04),'moss1')


def pillar(B,x,y,h=1.2,r=.31):
    B.rod('Basalt_columns',(x,-y,0),(x,-y,h),r,r*.88,'stone_dark',6)
    B.rod('Basalt_caps',(x,-y,h),(x,-y,h+.04),r*.89,r*.89,'stone1',6)
    B.rod('Ember_seams',(x-r*.77,-y-.12,.18),(x-r*.73,-y-.12,h*.8),.013,.012,'ember',4)


def lamp(B,x,y,theme):
    if theme in ['forest','marsh']:F.lantern(B,x,y,True);return
    B.rod('Lantern_plinth',(x,-y,.01),(x,-y,.13),.15,.15,'stone_dark',8)
    B.box('Lantern_cage',(x,-y,.32),(.19,.19,.32),'metal')
    B.box('Lantern_glass',(x,-y-.002,.33),(.14,.20,.21),'ghost' if theme=='grave' else 'ember' if theme=='rift' else 'lantern')
    for dx in [-.095,.095]:B.box('Lantern_bars',(x+dx,-y-.104,.32),(.024,.018,.31),'metal')
    B.rod('Lantern_roof',(x,-y,.50),(x,-y,.61),.16,0,'metal',6)
    d=bpy.data.lights.new('Warm_local_light','POINT');d.energy=11;d.color=(.19,.8,.61) if theme=='grave' else (1,.38,.10);d.shadow_soft_size=.30
    o=bpy.data.objects.new('Warm_local_light',d);o.location=(x,-y,.4);bpy.context.collection.objects.link(o)


def timber(B,x,y,w=1.4):
    for dx in [-w/2,w/2]:
        B.box('Mine_timber_post',(x+dx,-y,.58),(.16,.19,1.16),'wood0')
        for z in [.15,.88]:B.box('Timber_iron_strap',(x+dx,-y,z),(.19,.22,.07),'metal')
        B.rod('Timber_brace',(x+dx,-y,.78),(x+dx*.5,-y,1.13),.065,.055,'wood1',6)
    B.box('Mine_timber_lintel',(x,-y,1.20),(w+.3,.28,.20),'wood2')


def cart(B,x,y):
    for dx in [-.27,.27]:
        for dy in [-.24,.24]:B.rod('Cart_wheels',(x+dx,-y+dy-.035,.16),(x+dx,-y+dy+.035,.16),.14,.14,'metal',10)
    B.box('Cart_bottom',(x,-y,.24),(.72,.62,.13),'wood0')
    for dx in [-.36,.36]:B.box('Cart_sides',(x+dx,-y,.46),(.065,.66,.40),'metal')
    for dy in [-.30,.30]:B.box('Cart_ends',(x,-y+dy,.46),(.70,.06,.40),'wood2')
    for j in range(6):B.blob('Cart_ore',(x+B.rng.uniform(-.25,.25),-y+B.rng.uniform(-.23,.23),.57),(.16,.12,.13),'stone1')
    crystal(B,x,y,.22,.59)


def tomb(B,x,y,s=.8):
    B.box('Gravestone_foot',(x,-y,.06),(.54*s,.38*s,.12),'stone_dark')
    B.box('Gravestone_slab',(x,-y,.35*s),(.38*s,.15*s,.60*s),'stone1',B.rng.uniform(-.06,.06))
    B.blob('Gravestone_crown',(x,-y,.65*s),(.19*s,.08*s,.13*s),'stone1')
    for z,w in [(.43,.22),(.34,.17),(.26,.12)]:B.box('Gravestone_epitaph',(x,-y-.081,z*s),(w*s,.012,.027*s),'stone_dark')
    B.box('Grave_moss_bed',(x,-y-.38,.025),(.48*s,.64*s,.05),'moss1')


def crypt(B,x,y):
    B.box('Crypt_base',(x,-y,.09),(1.8,1.30,.18),'stone_dark')
    B.box('Crypt_chamber',(x,-y,.57),(1.53,1.02,.92),'stone0')
    B.box('Crypt_door',(x,-y-.52,.54),(.51,.03,.78),'stone_dark')
    for dx in [-.34,.34]:B.box('Crypt_pilasters',(x+dx,-y-.56,.56),(.15,.16,.92),'bone')
    B.box('Crypt_lintel',(x,-y-.56,1.0),(.85,.19,.15),'stone2')
    verts=[(x-.97,-y-.68,1.06),(x+.97,-y-.68,1.06),(x+.97,-y+.68,1.06),(x-.97,-y+.68,1.06),(x,-y-.68,1.47),(x,-y+.68,1.47)]
    B.add('Crypt_gabled_roof',verts,[(0,1,4),(3,5,2),(0,4,5,3),(1,2,5,4)],'stone_dark')
    for dy in [-.55,-.27,0,.27,.55]:
        B.rod('Crypt_roof_ribs',(x,-y+dy,1.48),(x+.97,-y+dy,1.06),.024,.024,'stone1',5)
    lamp(B,x-.67,y+.64,'grave');lamp(B,x+.67,y+.64,'grave')


def throne(B,x,y):
    for i in range(3):B.box('Throne_steps',(x,-y-.16*i,.09+i*.12),(1.7-i*.18,1.2-i*.12,.18),'stone_dark')
    B.box('Throne_seat',(x,-y,.64),(.92,.7,.22),'stone1')
    B.box('Throne_back',(x,-y+.30,1.2),(.78,.19,1.16),'stone_dark')
    for dx in [-.48,.48]:B.box('Throne_arms',(x+dx,-y,.82),(.17,.79,.22),'stone1');pillar(B,x+dx,y-.3,1.5,.16)
    for dx in [-.25,0,.25]:B.rod('Throne_crown',(x+dx,-y+.32,1.72),(x+dx,-y+.32,2.1 if dx==0 else 1.98),.14,0,'stone1',5)
    B.blob('Throne_ember_sigil',(x,-y+.19,1.40),(.095,.025,.18),'ember')


def decorations(B,m):
    theme=m['id'];roads=expanded(m);high=set(map(tuple,m['high']))
    reserved=roads|high|{tuple(c['cell']) for c in m['cores']}|{tuple(p) for ps in m['special'].values() for p in ps}
    used=[]
    def safe(x,y,r=.3,h=.3):
        return x-r>=-.38 and x+r<=15.30 and y-h*.94-r>=-.74 and y+r<=11.24 and all(abs(x-px)>r+.59 or y+r<py-.59 or y-h*.94-r>py+.59 for px,py in reserved) and all((x-xx)**2+(y-yy)**2>(r+rr+.2)**2 for xx,yy,rr in used)
    candidates=[(x+.10,y+.10) for y in range(1,11) for x in range(15)]+[(x,.4) for x in range(1,15)]+[(x,10.5) for x in range(15)]
    B.rng.shuffle(candidates)
    def place(fn,count,r,h):
        done=0
        for x,y in candidates:
            if safe(x,y,r,h):fn(x,y);used.append((x,y,r));done+=1
            if done>=count:break
        return done
    if theme in ['forest','marsh']:
        place(lambda x,y:F.tree(B,x,y,1.85 if theme=='marsh' else 2.1,.66,theme=='marsh'),5 if theme=='forest' else 4,.92,2.50)
        if theme=='marsh':place(lambda x,y:F.pool(B,x,y,.68,.52),4,.80,.12)
        place(lambda x,y:F.fallen_log(B,x,y,1.15,B.rng.uniform(-.6,.6)),3,.75,.38)
    elif theme=='cave':
        # A cut-away mineral wall retains the chapter's cave silhouette.
        for x in [i*.68 for i in range(22)]:
            for y in [.08,10.62]:
                if safe(x,y,.38,.61):
                    B.blob('Cave_border_strata',(x,-y,.26),(.42,.37,.40),'stone_dark',B.rng.random()*6)
                    B.blob('Cave_border_faces',(x-.09,-y-.04,.51),(.28,.29,.25),'stone0',B.rng.random()*6)
        place(lambda x,y:timber(B,x,y,1.3),2,.90,1.35)
        place(lambda x,y:cart(B,x,y),1,.58,.93)
        place(lambda x,y:(rocks(B,x,y,.75),crystal(B,x+.12,y-.08,.50,.1)),6,.65,.85)
    elif theme=='grave':
        place(lambda x,y:crypt(B,x,y),1,1.15,1.57)
        place(lambda x,y:F.tree(B,x,y,1.8,.56,True),2,.82,2.25)
        place(lambda x,y:tomb(B,x,y,B.rng.uniform(.72,.96)),15,.48,.85)
    else:
        place(lambda x,y:throne(B,x,y),1,1.05,2.13)
        place(lambda x,y:pillar(B,x,y,B.rng.uniform(.70,1.18),.30),12,.40,1.25)
        place(lambda x,y:crystal(B,x,y,.60),5,.48,.85)
    place(lambda x,y:lamp(B,x,y,theme),4,.30,1.08 if theme in ['forest','marsh'] else .65)
    # Low cover and material detail have their own conservative route clearance.
    for y in range(11):
        for x in range(15):
            if not safe(x,y,.22,.24):continue
            if B.rng.random()<.65:
                B.blob('Ground_rocks',(x+B.rng.uniform(-.22,.22),-y,.06),(.20,.15,.095),'stone_dark')
            if theme=='marsh':F.reed(B,x+.1,y+.1,.26)
            elif theme in ['forest','grave']:F.fern(B,x,y,.26)
            elif B.rng.random()<.5:rocks(B,x,y,.30)
    # Theme devices are modeled on exactly their data-defined positions.
    for x,y in m['special'].get('veins',[]):
        for dx,dy in [(-.44,-.29),(.44,.29)]:crystal(B,x+dx,y+dy,.20,.05)
        B.rod('Ore_vein_inlay',(x-.3,-y+.18,.253),(x-.14,-y-.10,.253),.014,.014,'crystal',5)
    for x,y in m['special'].get('lamps',[]):
        # Mechanic lanterns use a low plinth so neighboring units remain visible.
        # Their lit/off state and tall glow are drawn by the game.
        B.rod('Mechanic_lamp_plinth',(x,-y,.01),(x,-y,.13),.22,.18,'stone_dark',8)
        B.box('Mechanic_lamp_socket',(x,-y,.18),(.16,.16,.14),'metal')
        B.box('Mechanic_lamp_glass',(x,-y,.22),(.10,.17,.08),'lantern_dim')
    for x,y in m['special'].get('totems',[]):
        B.rod('Mourning_totem',(x,-y,0),(x,-y,.16),.28,.28,'stone_dark',8)
        B.box('Mourning_marker',(x,-y,.32),(.25,.22,.45),'stone1')
        B.blob('Mourning_rune',(x,-y-.12,.37),(.055,.025,.10),'ghost')
    for x,y in m['special'].get('fissures',[]):
        points=[(x-.35,-y-.42,.083),(x-.12,-y-.12,.083),(x-.29,-y+.05,.083),(x+.06,-y+.16,.083),(x+.29,-y+.42,.083),(x+.12,-y+.07,.083),(x+.22,-y-.13,.083)]
        B.add('Fissure_shadow',points,[tuple(range(7))],'stone_dark')
        for p1,p2 in zip(points[:4],points[1:5]):B.rod('Fissure_embers',p1,p2,.015,.015,'ember',4)
    return {'large_prop_positions':[[round(x,3),round(y,3),r] for x,y,r in used]}


def scene_validation(m):
    scene=bpy.context.scene;cam=scene.camera;bpy.context.view_layer.update();checks=[];clear=[]
    for x,y in sorted(expanded(m)|set(map(tuple,m['high']))|{tuple(c['cell']) for c in m['cores']}):
        target=Vector((x,-y,0));v=world_to_camera_view(scene,cam,target)
        err=max(abs(v.x*960-(30+60*x)),abs((1-v.y)*550-(45+44*y)));checks.append(err)
        # Cast along the parallel camera ray toward the actual tile surface.
        target.z=.245 if [x,y] in m['high'] else .07
        direction=cam.rotation_euler.to_matrix()@Vector((0,0,-1))
        hit,loc,normal,index,obj,matrix=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),target-direction*40,direction)
        clear.append({'cell':[x,y],'first_hit':obj.name if hit else None,'hit_z':round(loc.z,4) if hit else None})
    assert max(checks)<.001
    return {'max_projection_error_px':max(checks),'rays':clear}


def build(m):
    sid=m['layout_id'];theme=m['id'];target=ROOT/'assets/hd/levels'/sid/'background.png';folder=OUT/sid
    target.parent.mkdir(parents=True,exist_ok=True);folder.mkdir(parents=True,exist_ok=True)
    if target.exists() and (folder/'validation.json').exists() and not a.force:
        print('SKIP_COMPLETE',sid,flush=True);return
    seed=93441+int(sid[0])*1000+int(sid[-1])*73
    B=F.Builder(seed);bpy.data.orphans_purge(do_recursive=True);chapter_palette(B,theme);F.terrain(B,theme=='marsh')
    roads=expanded(m);F.path_tiles(B,m,theme=='marsh',roads)
    for x,y in m['high']:F.platform(B,x,y,theme=='marsh')
    decor=decorations(B,m);B.bake();F.lighting_and_camera(B,m)
    scene=bpy.context.scene;scene.cycles.samples=a.samples;scene.cycles.max_bounces=5;scene.cycles.diffuse_bounces=3;scene.cycles.glossy_bounces=2
    scene.view_settings.exposure=.45 if theme in ['cave','grave','rift'] else .55
    if theme=='rift':scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.075,.15,1)
    scene['layout_id']=sid;scene['theme']=theme;scene['layout_source']='data/level_maps.json';scene['original_art']='Original procedural Blender geometry';scene['platform_top_z']=.245
    scene.render.filepath='//'+os.path.relpath(target,folder)
    report={'layout_id':sid,'theme':theme,'seed':seed,'samples':a.samples,'size':[960,550],'route_cells':len(roads),'platforms':len(m['high']),'cores':m['cores'],'scene_objects':len(scene.objects),**decor,**scene_validation(m)}
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'scene.blend'))
    bpy.ops.export_scene.gltf(filepath=str(folder/'scene.glb'),export_format='GLB',export_apply=True,export_cameras=True,export_lights=True)
    (folder/'validation.json').write_text(json.dumps(report,indent=2))
    start=time.time();bpy.ops.render.render(write_still=True)
    report['render_seconds']=round(time.time()-start,2);(folder/'validation.json').write_text(json.dumps(report,indent=2))
    print('LEVEL_COMPLETE',sid,'seconds',report['render_seconds'],flush=True)

for sid in (a.ids or list(LAYOUTS)):
    m=LAYOUTS[sid]
    # Preserve exact validated first-stage assets; all other stages rebuild geometry.
    base=BASE[m['id']]
    same=all(m[k]==base[k] for k in ['routes','air','high','special','core'])
    if sid.endswith('-1') and same:
        target=ROOT/'assets/hd/levels'/sid;target.mkdir(parents=True,exist_ok=True);folder=OUT/sid;folder.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/'assets/hd/maps'/m['id']/'background.png',target/'background.png')
        source=ROOT/'art_source/blender'/m['id'] if m['id'] in ['forest','marsh'] else ROOT/'art_source/blender/sim'
        for suffix in ['blend','glb']:shutil.copy2(source/(m['id']+'.'+suffix),folder/('scene.'+suffix))
        (folder/'validation.json').write_text(json.dumps({'layout_id':sid,'theme':m['id'],'reused_exact_first_stage':True,'layout_matches_base':True,'size':[960,550],'source':str(source.relative_to(ROOT)),'cores':m['cores']},indent=2))
        print('REUSED_MATCHING_BASE',sid,flush=True)
    else:build(m)
print('ALL_REQUESTED_LEVELS_COMPLETE',flush=True)
