"""Original cave, grave and rift dioramas. Run with Blender --background --python this.py.
Owns only assets/hd/maps/{cave,grave,rift} and art_source/blender/sim/.
"""
import bpy, math, random, json, sys, argparse
from mathutils import Vector
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'art_source/blender/sim'
SOURCE.mkdir(parents=True,exist_ok=True)
DESIGN=json.loads((ROOT/'data/design.json').read_text())
ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
p=argparse.ArgumentParser(); p.add_argument('--maps',nargs='+',default=['cave','grave','rift']); p.add_argument('--samples',type=int,default=24)
OPT=p.parse_args(ARGS)
R=random.Random(82717)
M={}; CURRENT=''; PROTECTED=set()


def material(name,color,rough=.8,metal=0,noise=0,emission=0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links; b=n.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if noise:
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=noise; t.inputs['Detail'].default_value=3
        c=n.new('ShaderNodeValToRGB'); c.color_ramp.elements[0].position=.18; c.color_ramp.elements[1].position=.82
        c.color_ramp.elements[0].color=(*[v*.63 for v in color],1); c.color_ramp.elements[1].color=(*[min(v*1.32,1) for v in color],1)
        l.new(t.outputs['Fac'],c.inputs[0]); l.new(c.outputs['Color'],b.inputs['Base Color'])
        bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.19; bump.inputs['Distance'].default_value=.07
        l.new(t.outputs['Fac'],bump.inputs['Height']); l.new(bump.outputs['Normal'],b.inputs['Normal'])
    if emission:
        b.inputs['Emission Color'].default_value=(*color,1); b.inputs['Emission Strength'].default_value=emission
    return m


def setmat(ob,mat):
    ob.data.materials.append(M[mat] if isinstance(mat,str) else mat); return ob


def cube(name,loc,scale,mat,bevel=.04,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; o.rotation_euler.z=rot
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('Hand softened edges','BEVEL'); mod.width=bevel; mod.segments=2
        o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    return setmat(o,mat)


def ico(name,loc,scale,mat,sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc); o=bpy.context.object; o.name=name; o.scale=scale
    o.rotation_euler=(R.uniform(-.3,.3),R.uniform(-.25,.25),R.uniform(0,6.28)); return setmat(o,mat)


def cyl(name,loc,rad,depth,mat,vertices=10,rad2=None):
    if rad2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=rad,depth=depth,location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=rad,radius2=rad2,depth=depth,location=loc)
    o=bpy.context.object; o.name=name; return setmat(o,mat)


def beam(name,a,b,r,mat,vertices=8,r2=None):
    a,b=Vector(a),Vector(b); d=b-a; o=cyl(name,(a+b)*.5,r,d.length,mat,vertices,r2)
    o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); return o


def curve(name,points,r,mat):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.resolution_u=8; c.bevel_depth=r; c.bevel_resolution=2
    s=c.splines.new('BEZIER'); s.bezier_points.add(len(points)-1)
    for b,p in zip(s.bezier_points,points): b.co=p; b.handle_left_type='AUTO'; b.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); setmat(o,mat); return o


def mesh(name,verts,faces,mat):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update(); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return setmat(o,mat)


def point_light(name,loc,color,energy,radius=.35):
    d=bpy.data.lights.new(name,'POINT'); d.color=color; d.energy=energy; d.shadow_soft_size=radius; o=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(o); o.location=loc


def logical(x,y,z=0): return (x,-y,z)


def route_cells(m):
    result=set()
    for route in m['routes'].values():
        for a,b in zip(route,route[1:]):
            dx=(b[0]>a[0])-(b[0]<a[0]); dy=(b[1]>a[1])-(b[1]<a[1]); x,y=a
            result.add((x,y))
            while [x,y]!=b: x+=dx; y+=dy; result.add((x,y))
    return result


def safe(x,y,r=.3,h=.2):
    # Include upward projected silhouette in the deployment/road clearance check.
    return all(abs(x-px)>r+.57 or y+r<py-.57 or y-h*.93-r>py+.57 for px,py in PROTECTED)


def crystal(x,y,z=0,size=.55,mat='crystal'):
    for j in range(3):
        a=j*2.1+R.random(); rad=size*R.uniform(.14,.24); height=size*R.uniform(.6,1.3)
        o=cyl('Mineral crystal', (x+math.cos(a)*size*.2,-y+math.sin(a)*size*.2,z+height/2),rad,height,mat,5,0)
        o.rotation_euler=(R.uniform(-.25,.25),R.uniform(-.25,.25),R.random())
        cyl('Crystal growth foot',(o.location.x,o.location.y,z+.04),rad*1.3,.09,'darkstone',6)


def grass(x,y,mat='moss',count=5):
    for j in range(count):
        xx=x+R.uniform(-.15,.15); yy=-y+R.uniform(-.15,.15); height=R.uniform(.09,.25)
        mesh('Grass blades',[(xx-.025,yy,0.02),(xx+.025,yy,0.02),(xx+R.uniform(-.09,.09),yy+.03,height)],[(0,1,2)],mat)


def rock_cluster(x,y,s=.6):
    for j in range(4):
        xx=x+R.uniform(-s*.45,s*.45); yy=-y+R.uniform(-s*.45,s*.45); size=s*R.uniform(.25,.65)
        ico('Broken mineral strata',(xx,yy,size*.42),(size,size*.7,size*.7),'stone',1)
        if j==0: ico('Moss on stone',(xx-.01,yy+.015,size*.85),(size*.8,size*.6,.04),'moss',1)


def lantern(x,y,z=.1,ghost=False):
    mat='ghost' if ghost else 'amber'
    cyl('Lantern pedestal',logical(x,y,z+.06),.16,.12,'darkstone',8)
    cyl('Lantern metal base',logical(x,y,z+.18),.10,.09,'iron',8)
    cyl('Lantern warm glass',logical(x,y,z+.34),.074,.24,mat,6)
    for a in [0,math.pi/2,math.pi,math.pi*1.5]:
        beam('Lantern cage',logical(x+.09*math.cos(a),y+.09*math.sin(a),z+.21),logical(x+.09*math.cos(a),y+.09*math.sin(a),z+.49),.014,'iron',5)
    cyl('Lantern cap',logical(x,y,z+.5),.145,.1,'iron',6,0)
    point_light('Lantern glow',logical(x,y,z+.38),(.25,.85,.73) if ghost else (1,.44,.12),11,.2)


def setup(m):
    global M,CURRENT,PROTECTED,R
    CURRENT=m['id']; R=random.Random({'cave':8342,'grave':1832,'rift':6342}[CURRENT])
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    for d in list(bpy.data.materials): bpy.data.materials.remove(d)
    palette={
      'cave':{'soil':(.095,.115,.105),'stone':(.22,.27,.26),'road':(.30,.32,.27),'rim':(.115,.16,.15),'moss':(.12,.23,.12),'crystal':(.12,.57,.53)},
      'grave':{'soil':(.10,.145,.155),'stone':(.29,.36,.36),'road':(.27,.32,.30),'rim':(.095,.15,.17),'moss':(.11,.24,.20),'crystal':(.20,.55,.47)},
      'rift':{'soil':(.105,.10,.14),'stone':(.18,.17,.23),'road':(.29,.26,.30),'rim':(.065,.065,.10),'moss':(.21,.12,.14),'crystal':(.77,.23,.12)}
    }[CURRENT]
    M={k:material(k,v,noise=5 if k not in ['crystal'] else 0,emission=.7 if k=='crystal' else 0) for k,v in palette.items()}
    for k,c in {'darkstone':(.075,.105,.115),'wood':(.21,.125,.065),'woodlight':(.36,.245,.115),'iron':(.10,.14,.14),'gold':(.49,.31,.12),'bone':(.40,.42,.35),'leaf':(.115,.25,.22),'deadwood':(.15,.12,.14)}.items(): M[k]=material(k,c,noise=7)
    M['amber']=material('Honey glass',(1,.40,.075),rough=.3,emission=2.5)
    M['ghost']=material('Spirit glass',(.16,.68,.51),rough=.3,emission=1.8)
    M['ember']=material('Deep ember',(.85,.12,.025),rough=.5,emission=2)
    M['fissure']=material('Fissure shadow',(.025,.016,.035),rough=.95)
    scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=OPT.samples; scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED'; scene.render.threads=4
    scene.render.resolution_x=960; scene.render.resolution_y=550; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'; scene.render.film_transparent=False
    scene.world.color=(.06,.07,.08); scene.world.use_nodes=True; scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.105,.16,.18,1); scene.world.node_tree.nodes['Background'].inputs[1].default_value=.37
    scene.view_settings.view_transform='AgX'; scene.view_settings.look='AgX - Medium High Contrast'; scene.view_settings.exposure=.35
    camd=bpy.data.cameras.new('Tactical orthographic camera'); cam=bpy.data.objects.new('Tactical orthographic camera',camd); scene.collection.objects.link(cam)
    target=Vector((7.5,-5.227272727,0)); elevation=math.asin(44/60)
    cam.location=target+Vector((0,-20,20*math.tan(elevation))); cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); camd.type='ORTHO'; camd.ortho_scale=16; scene.camera=cam
    for name,loc,power,size,color in [('Upper left softbox',(-3,1,12),1750,8,(.84,.94,1)),('Cool rim',(13,4,8),950,7,(.34,.62,.65))]:
        d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.shape='DISK'; d.size=size; d.color=color; o=bpy.data.objects.new(name,d); scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector((7,-5,0))-o.location).to_track_quat('-Z','Y').to_euler()
    routes=route_cells(m); PROTECTED=routes|set(map(tuple,m['high']))|{tuple(m['core'])}
    for value in m['special'].values(): PROTECTED|=set(map(tuple,value))
    cube('Solid diorama earth slab',(7,-5,-.38),(16.7,12.5,.65),'rim',.18)
    cube('Natural battlefield surface',(7,-5,-.055),(16.6,12.4,.14),'soil',.14)
    # Rough low terrain islands, never obstructing the route or a deployment site.
    for i in range(135):
        x=R.uniform(-.4,14.6); y=R.uniform(-.35,10.7); rad=R.uniform(.1,.38)
        if safe(x,y,rad,.1): ico('Ground relief',logical(x,y,-.025),(rad,rad*.7,R.uniform(.035,.08)),'moss' if i%3==0 else 'soil',1)
    # Individually joined stone pavers make the actual route unambiguous.
    for x,y in sorted(routes):
        cube('Route paving %d %d'%(x,y),logical(x,y,.025),(.985,.985,.10),'road',.065)
        for j in range(3):
            xx=x+R.uniform(-.34,.34); yy=y+R.uniform(-.34,.34)
            curve('Route hairline joint',[logical(xx-.07,yy,.08),logical(xx+.01,yy+.04,.081),logical(xx+.10,yy+.01,.08)],.006,'rim')
        # Low edge courses only on exposed sides.
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            if (x+dx,y+dy) not in routes and (x+dx,y+dy) not in set(map(tuple,m['high'])):
                s=(.055,.76,.10) if dx else (.76,.055,.10)
                cube('Route edge stone',logical(x+dx*.48,y+dy*.48,.025),s,'stone',.025)
    for x,y in m['high']:
        cube('Raised deployment foundation %d %d'%(x,y),logical(x,y,.075),(.96,.96,.28),'darkstone',.055)
        cube('Raised deployment top 0.245 %d %d'%(x,y),logical(x,y,.215),(.86,.86,.06),'stone',.04)
        # Height .245 is the shared sprite elevation contract.
        for dx,dy in [(-.39,-.39),(.39,-.39),(-.39,.39),(.39,.39)]:
            cube('Platform brass corner',logical(x+dx,y+dy,.247),(.12,.12,.012),'gold',.015)
    for i in range(185):
        x=R.uniform(-.5,14.6); y=R.uniform(-.2,10.8)
        if safe(x,y,.17,.18):
            if i%3==0: ico('Loose grit',logical(x,y,.045),(.07,.09,.055),'stone')
            else: grass(x,y,'moss',R.randint(2,4))
    report=[]
    for x,y in [(0,0),(14,10),(7,5),(2,1)]:
        v=world_to_camera_view(scene,cam,Vector(logical(x,y)))
        px,py=v.x*960,(1-v.y)*550; expected=(30+60*x,45+44*y)
        report.append({'tile':[x,y],'pixel':[round(px,6),round(py,6)],'expected':expected,'error_px':math.hypot(px-expected[0],py-expected[1])})
    assert max(r['error_px'] for r in report)<.001,report
    return report


def mine_support(x,y,w=1.2):
    for dx in [-w/2,w/2]:
        cube('Timber upright',logical(x+dx,y,.62),(.16,.20,1.22),'wood',.035)
        cube('Iron timber foot',logical(x+dx,y,.12),(.19,.23,.16),'iron',.02)
        for z in [.2,.95]: cube('Iron timber strap',logical(x+dx,y,z),(.185,.225,.07),'iron',.015)
    cube('Heavy lintel',logical(x,y,1.26),(w+.28,.28,.19),'woodlight',.04)
    for dx in [-1,1]: beam('Diagonal timber brace',logical(x+dx*w/2,y,.78),logical(x+dx*(w/2-.3),y,1.2),.065,'wood',6)


def mine_cart(x,y):
    for dx in [-.26,.26]:
        for dy in [-.22,.22]:
            o=cyl('Mine cart wheel',logical(x+dx,y+dy,.17),.14,.07,'iron',10); o.rotation_euler.x=math.pi/2
    cube('Cart underframe',logical(x,y,.24),(.68,.60,.12),'wood',.035)
    for dx in [-.35,.35]: cube('Cart metal side',logical(x+dx,y,.48),(.07,.66,.42),'iron',.035)
    for dy in [-.30,.30]: cube('Cart timber side',logical(x,y+dy,.48),(.70,.07,.42),'woodlight',.03)
    for j in range(7): ico('Cart ore',logical(x+R.uniform(-.26,.26),y+R.uniform(-.2,.2),.56),(.15,.13,.14),'stone')
    crystal(x,y,.57,.23)


def cave(m):
    # Strata form a cut-away cave wall around the clear mine floor.
    for i in range(35):
        x=R.uniform(-.8,15.2); y=R.choice([R.uniform(-.9,.1),R.uniform(10.4,11.1)])
        s=R.uniform(.35,.8); h=R.uniform(.45,1.05)
        if safe(x,y,s*.75,h):
            ico('Cave wall lower strata',logical(x,y,h*.38),(s,s*.65,h*.65),'darkstone',1)
            ico('Cave wall upper strata',logical(x-.12,y+.03,h*.80),(s*.65,s*.52,h*.43),'stone',1)
    for x,y in [(1.0,4.8),(2.1,6.1),(8.3,1.3),(11.4,2.2),(13.5,2.0),(13.1,10.2),(1.0,10.6)]:
        if safe(x,y,.6,.8): rock_cluster(x,y,.85); crystal(x+.15,y-.13,.1,.55)
    mine_support(8.8,.7,1.65); mine_support(7.8,10.4,1.6)
    # Receding ore rails in an unused side alcove, not across tactical roads.
    for dx in [-.22,.22]: beam('Side mine rail',logical(11.0+dx,1.0,.08),logical(11.0+dx,3.6,.08),.035,'iron')
    for y in [1.1,1.5,1.9,2.3,2.7,3.1,3.5]: cube('Rail sleeper',logical(11,y,.03),(.72,.12,.08),'wood',.025)
    mine_cart(11,2.2)
    for x,y in [(1.2,4.3),(8.5,1.2),(12.8,3.3),(2.1,10.1),(8.2,9.6)]:
        if safe(x,y,.25,.55): lantern(x,y)
    for x,y in [(3,3),(8,6)]:
        # Mineral seam sits flush around the deployment top, preserving its center.
        for dx,dy in [(-.48,-.27),(.48,.26),(.28,-.48)]: crystal(x+dx,y+dy,.04,.22)
        curve('Ore vein',[logical(x-.39,y+.30,.252),logical(x-.19,y+.15,.252),logical(x-.31,y-.1,.252)],.016,'crystal')
    for x,y in [(1.4,6.6),(9,2.1),(13.8,6.1)]:
        if safe(x,y,.38,.55):
            cyl('Supplies barrel',logical(x,y,.25),.23,.5,'wood',12)
            for z in [.12,.39]: cyl('Barrel iron hoop',logical(x,y,z),.24,.04,'iron',12)
    for i in range(45):
        x=R.uniform(0,14); y=R.uniform(0,10)
        if safe(x,y,.3,.4): rock_cluster(x,y,R.uniform(.2,.45))


def tombstone(x,y,s=1,tilt=0):
    cube('Tombstone footing',logical(x,y,.055),(.52*s,.35*s,.11),'darkstone',.045)
    o=cube('Weathered tombstone',logical(x,y,.36*s),(.38*s,.14*s,.60*s),'stone',.06); o.rotation_euler.y=tilt
    ico('Tombstone round crown',logical(x,y,.66*s),(.19*s,.075*s,.12*s),'stone',2)
    cube('Carved epitaph',logical(x,y+.077,.40*s),(.20*s,.012,.035*s),'darkstone',.005)
    cube('Carved epitaph',logical(x,y+.078,.31*s),(.14*s,.012,.025*s),'darkstone',.003)
    cube('Grave bed',logical(x,y+.38,.018),(.47*s,.62*s,.035),'moss',.04)


def ruined_wall(x,y,n=4):
    for layer in range(3):
        for j in range(n-(1 if layer==2 else 0)):
            xx=x+(j-(n-1)/2)*.44+(layer%2)*.12
            cube('Crypt wall individual block',logical(xx,y,.14+layer*.24),(.415,.29,.22),'stone',.035, R.uniform(-.035,.035))
    for xx in [x-.9,x+.8]: ico('Fallen masonry',logical(xx,y+.35,.09),(.25,.18,.14),'stone')


def willow(x,y):
    curve('Willow ancient trunk',[logical(x,y,0),logical(x-.1,y,1),logical(x+.12,y+.1,2.0),logical(x-.05,y,2.5)],.16,'deadwood')
    for a in [0,.9,1.8,2.8,3.8,4.8]:
        ex=x+math.cos(a)*.9; ey=y+math.sin(a)*.55
        curve('Willow branch',[logical(x,y,1.5),logical(x+math.cos(a)*.5,y+math.sin(a)*.3,2.25),logical(ex,ey,2.18)],.06,'deadwood')
        for j in range(3):
            xx=ex+R.uniform(-.2,.2); yy=ey+R.uniform(-.16,.16)
            curve('Drooping willow tendril',[logical(xx,yy,2.2),logical(xx+.10,yy+.05,1.6),logical(xx+.12,yy+.06,R.uniform(.75,1.15))],.017,'leaf')
            for k in range(5): ico('Willow narrow leaves',logical(xx+.1,yy+.05,1.1+k*.18),(.045,.10,.13),'leaf')
    for a in [0,1.4,2.7,4.1,5.2]: curve('Exposed willow roots',[logical(x,y,.14),logical(x+math.cos(a)*.45,y+math.sin(a)*.45,.06),logical(x+math.cos(a)*.85,y+math.sin(a)*.85,.02)],.045,'deadwood')


def crypt(x,y):
    cube('Crypt raised plinth',logical(x,y,.10),(1.85,1.27,.20),'darkstone',.08)
    cube('Crypt closed chamber',logical(x,y,.59),(1.57,1.0,.94),'stone',.05)
    cube('Crypt dark door',logical(x,y+.51,.55),(.50,.025,.80),'darkstone',.025)
    for dx in [-.34,.34]: cube('Crypt door pilaster',logical(x+dx,y+.56,.56),(.15,.17,.91),'bone',.025)
    cube('Crypt engraved lintel',logical(x,y+.56,1.02),(.85,.20,.16),'stone',.03)
    verts=[(x-.98,-y-.69,1.08),(x+.98,-y-.69,1.08),(x+.98,-y+.69,1.08),(x-.98,-y+.69,1.08),(x,-y-.69,1.51),(x,-y+.69,1.51)]
    mesh('Crypt gable roof',verts,[(0,1,4),(3,5,2),(0,4,5,3),(1,2,5,4)],'darkstone')
    for dy in [-.58,-.3,0,.3,.58]: beam('Crypt roof rib',(x,-y+dy,1.51),(x+.98,-y+dy,1.08),.025,'stone',6)
    lantern(x-.68,y+.65,.19,True); lantern(x+.68,y+.65,.19,True)


def grave(m):
    crypt(10.7,1.3); willow(1.0,5.25); willow(14.1,2.1)
    ruined_wall(5.6,.1,6); ruined_wall(7.8,10.55,5); ruined_wall(13.8,10.45,4)
    for x,y,s in [(1.3,.3,.9),(3.6,.6,.8),(4.3,4.4,.8),(1.3,7.2,.9),(7.6,3.5,.8),(8.5,1.3,.8),(8.3,5.2,.75),(11.9,1.6,.8),(14.1,4,.9),(14.1,9.9,.8),(5,10.1,.8),(10.4,10.3,.8)]:
        if safe(x,y,.35,.85): tombstone(x,y,s,R.uniform(-.16,.16))
    for x,y in [(5,4),(9,6)]:
        # A low mourning reliquary marks the exact interactive device tile.
        cyl('Mourning totem base',logical(x,y,.09),.29,.18,'darkstone',8)
        cube('Mourning totem monument',logical(x,y,.32),(.25,.22,.46),'stone',.035)
        ico('Spirit rune stone',logical(x,y+.12,.37),(.06,.025,.10),'ghost',1)
        for a in [0,2.1,4.2]: cyl('Totem candle',logical(x+math.cos(a)*.24,y+math.sin(a)*.24,.19),.03,.2,'bone',7)
        point_light('Mourning totem glow',logical(x,y,.48),(.16,.75,.56),12,.4)
    for x,y in [(3.7,1),(6.8,4),(11.7,6.7),(7.1,9.7),(.8,8.1)]:
        if safe(x,y,.25,.6): lantern(x,y,.03,True)
    # Broken iron fencing and repeated posts read as a ruined cemetery boundary.
    for x,y in [(3.5,10.8),(8.7,.2),(13.8,10.75)]:
        for j in range(7):
            xx=x+(j-3)*.21; beam('Old cemetery fence spike',logical(xx,y,.08),logical(xx,y,.58+(.12 if j%2==0 else 0)),.018,'iron',5)
        for z in [.25,.48]: beam('Cemetery fence rail',logical(x-.7,y,z),logical(x+.7,y,z),.022,'iron',6)
    for i in range(38):
        x=R.uniform(.1,14.3); y=R.uniform(.1,10.5)
        if safe(x,y,.24,.25): rock_cluster(x,y,.3)


def basalt(x,y,h=1,r=.32):
    o=cyl('Basalt hexagonal column',logical(x,y,h/2),r,h,'darkstone',6,r*.88); o.rotation_euler.z=R.uniform(-.1,.1)
    cyl('Basalt weathered cap',logical(x,y,h+.015),r*.9,.035,'stone',6)
    if R.random()<.3: curve('Basalt ember seam',[logical(x-r*.8,y+.1,h*.3),logical(x-r*.72,y+.1,h*.8)],.012,'ember')


def root(x,y,dx,dy,h=.3):
    curve('Twisted ancient root',[logical(x,y,.06),logical(x+dx*.3,y+dy*.2,h),logical(x+dx*.7,y+dy*.8,h*.6),logical(x+dx,y+dy,.03)],.10,'deadwood')
    for t in [.35,.65]:
        xx=x+dx*t; yy=y+dy*t
        curve('Root fine branch',[logical(xx,yy,h*.7),logical(xx+.22,yy+.15,.08),logical(xx+.37,yy+.18,.02)],.034,'deadwood')


def throne(x,y):
    for i in range(3): cube('Throne obsidian steps',logical(x,y+.18*i,.09+i*.12),(1.7-i*.2,1.18-i*.15,.18),'darkstone',.055)
    cube('Duskroot throne seat',logical(x,y,.64),(.91,.7,.22),'stone',.05)
    cube('Duskroot throne back',logical(x,y-.30,1.21),(.78,.19,1.18),'darkstone',.045)
    for dx in [-.47,.47]:
        cube('Throne arm',logical(x+dx,y,.82),(.17,.79,.22),'stone',.04)
        basalt(x+dx,y-.3,1.54,.16)
    for dx in [-.26,0,.26]:
        cyl('Throne crown spike',logical(x+dx,y-.32,1.95 if dx==0 else 1.79),.14,.50,'stone',5,0)
    ico('Duskroot throne ember sigil',logical(x,y-.19,1.40),(.095,.025,.18),'ember',1)
    for sign in [-1,1]: root(x+sign*.3,y-.2,sign*1.2,.9,.8)


def rift(m):
    # A low broken throne dominates the back alcove while leaving every route readable.
    throne(9.2,1.4)
    for x,y,h,r in [(.2,4.4,1.2,.36),(1,4.9,.65,.31),(1.8,4.2,.95,.27),(12.5,.15,1.1,.32),(13.2,.1,1.5,.32),(13.8,.1,1.05,.29),(5.2,10.5,.8,.33),(6.0,10.5,1.15,.35),(6.7,10.4,.65,.29),(14.3,8.1,1.2,.35),(14.5,9.1,.8,.35)]:
        if safe(x,y,r,h): basalt(x,y,h,r)
    for x,y in [(4,3),(8,6),(11,4)]:
        # Flat jagged fissures preserve all deployment and route silhouettes.
        points=[(x-.36,-y-.43,.086),(x-.13,-y-.13,.087),(x-.30,-y+.06,.087),(x+.05,-y+.16,.087),(x+.29,-y+.43,.087),(x+.12,-y+.07,.087),(x+.23,-y-.14,.087)]
        mesh('Sealed fissure dark aperture',points,[tuple(range(len(points)))],'fissure')
        curve('Fissure ember edge',[points[0],points[1],points[2],points[3],points[4]],.018,'ember')
        for dx,dy in [(-.42,-.38),(.40,.35)]: ico('Fissure basalt fragment',logical(x+dx,y+dy,.11),(.11,.14,.10),'darkstone')
    for x,y in [(2.1,.1),(6.2,1.3),(10.0,10.5),(13.2,7),(1.3,7),(4.2,7.3),(7.4,2),(14.0,1.4)]:
        if safe(x,y,.35,.65):
            crystal(x,y,0,.55); rock_cluster(x,y,.45)
            point_light('Ember crystal glow',logical(x,y,.3),(1,.15,.025),13,.35)
    for x,y,dx,dy in [(0,6,1.4,.4),(6.6,.1,1.1,1.2),(13.8,10.3,-1.1,-.1),(5.0,10.5,-1.3,-.2),(14.6,2.3,-1.0,.1)]:
        if safe(x+dx*.5,y+dy*.5,.4,.4): root(x,y,dx,dy,.36)
    for i in range(70):
        x=R.uniform(-.1,14.5); y=R.uniform(0,10.6)
        if safe(x,y,.28,.3):
            ico('Shattered obsidian',logical(x,y,.08),(.17,.21,R.uniform(.08,.21)),'darkstone')
            if i%6==0: ico('Cooling ember',logical(x+.04,y,.03),(.045,.08,.02),'ember')
    # Thin ash streaks introduce direction without obscuring the tactical tile field.
    for x,y in [(2.1,7.8),(7.5,9.8),(11.7,1.3)]:
        if safe(x,y,.55,.05):
            for j in range(4): curve('Ash deposit line',[logical(x-.4,y+j*.08,.02),logical(x+.1,y+.08+j*.08,.02),logical(x+.5,y+.04+j*.08,.02)],.013,'stone')


def output(m,report):
    scene=bpy.context.scene; mapid=m['id']; out=ROOT/'assets/hd/maps'/mapid; out.mkdir(parents=True,exist_ok=True)
    scene['source_design']='data/design.json'; scene['map_id']=mapid; scene['tile_projection']='(30+60*x,45+44*y)'; scene['platform_top_z']=.245
    scene['original_art']='Procedural original Blender diorama, SylvaRune, 2026-12-02'
    report={'map':mapid,'resolution':[960,550],'camera_validation':report,'render':{'engine':'CYCLES','device':'CPU','threads':4,'samples':OPT.samples,'denoise':True},'objects':len(scene.objects),'route_tiles':[list(t) for t in sorted(route_cells(m))],'high_platforms':m['high'],'special':m['special']}
    (SOURCE/(mapid+'_validation.json')).write_text(json.dumps(report,indent=2))
    scene.render.filepath='//../../../assets/hd/maps/'+mapid+'/background.png'
    bpy.context.preferences.filepaths.save_version=0
    blend=SOURCE/(mapid+'.blend'); bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    # Export scene-native source including camera and punctual lights.
    bpy.ops.export_scene.gltf(filepath=str(SOURCE/(mapid+'.glb')),export_format='GLB',export_cameras=True,export_lights=True)
    bpy.ops.render.render(write_still=True)
    print('SIM_MAP_COMPLETE',mapid,str(out/'background.png'),flush=True)

for mapid in OPT.maps:
    m=next(m for m in DESIGN['maps'] if m['id']==mapid)
    print('SIM_MAP_BUILD',mapid,flush=True); report=setup(m); globals()[mapid](m); output(m,report)
print('SIM_ALL_COMPLETE',flush=True)
