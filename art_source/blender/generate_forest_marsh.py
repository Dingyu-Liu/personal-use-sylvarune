"""Original deterministic forest/marsh tactical dioramas.
Run: Blender --background --threads 4 --python this.py -- forest marsh
No external bitmap or model assets. Logical coordinates map to (x,-y,z).
"""
import bpy, math, random, json, sys, argparse
from pathlib import Path
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
ROOT = Path(__file__).resolve().parents[2]
TAU=math.tau

class Builder:
    def __init__(self,seed):
        self.rng=random.Random(seed); self.groups={}; self.mats={}
        bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
        for collection in list(bpy.data.collections):
            if collection.name != 'Collection' and collection.users == 0: bpy.data.collections.remove(collection)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1)
        proto=bpy.context.object
        self.ico=([tuple(v.co) for v in proto.data.vertices],[tuple(p.vertices) for p in proto.data.polygons])
        bpy.data.objects.remove(proto,do_unlink=True)
    def mat(self,name,color,rough=.85,metal=0,emit=0):
        m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*color,1)
        bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
        if emit:
            bs.inputs['Emission Color'].default_value=(*color,1); bs.inputs['Emission Strength'].default_value=emit
        self.mats[name]=m; return name
    def add(self,group,verts,faces,mat):
        k=(group,mat); vv,ff=self.groups.setdefault(k,([],[])); n=len(vv)
        vv.extend(verts); ff.extend([tuple(n+i for i in f) for f in faces])
    def box(self,g,loc,scale,mat,angle=0):
        x,y,z=loc; a,b,c=[v/2 for v in scale]; cs,sn=math.cos(angle),math.sin(angle)
        vs=[(x+u*cs-v*sn,y+u*sn+v*cs,z+w) for u,v,w in [(-a,-b,-c),(-a,-b,c),(-a,b,-c),(-a,b,c),(a,-b,-c),(a,-b,c),(a,b,-c),(a,b,c)]]
        self.add(g,vs,[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],mat)
    def blob(self,g,loc,scale,mat,angle=0):
        cs,sn=math.cos(angle),math.sin(angle); x,y,z=loc
        vv=[(x+(v[0]*scale[0])*cs-(v[1]*scale[1])*sn,y+(v[0]*scale[0])*sn+(v[1]*scale[1])*cs,z+v[2]*scale[2]) for v in self.ico[0]]
        self.add(g,vv,self.ico[1],mat)
    def crown(self,loc,scale,mat,angle=0):
        self.blob('Tree_canopies',loc,scale,mat,angle)
        # Individual four-sided leaves break up the broad crown surface.
        # Their geometry and discrete colors survive GLB export.
        for j in range(38):
            az=self.rng.uniform(0,TAU); zz=self.rng.uniform(-.40,.95)
            radial=math.sqrt(1-zz*zz)
            x=loc[0]+math.cos(az)*radial*scale[0]*.91
            y=loc[1]+math.sin(az)*radial*scale[1]*.91
            z=loc[2]+zz*scale[2]*.91
            a=self.rng.uniform(0,TAU); ll=self.rng.uniform(.07,.13)
            self.leaf('Canopy_leaf_detail',(x,y,z),(x+math.cos(a)*ll,y+math.sin(a)*ll,z+.025),ll*.42,self.rng.choice(['leaf0','leaf1','leaf2','moss0']),bend=.012)
    def rod(self,g,a,b,r1,r2,mat,n=8):
        a,b=Vector(a),Vector(b); d=(b-a).normalized(); q=Vector((0,0,1))
        if abs(d.dot(q))>.95: q=Vector((1,0,0))
        u=d.cross(q).normalized(); v=d.cross(u).normalized()
        vs=[tuple(p+(u*math.cos(TAU*j/n)+v*math.sin(TAU*j/n))*r) for p,r in [(a,r1),(b,r2)] for j in range(n)]
        faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        self.add(g,vs,faces,mat)
    def poly(self,g,xy,z,mat):
        self.add(g,[(x,y,z) for x,y in xy],[tuple(range(len(xy)))],mat)
    def leaf(self,g,base,tip,width,mat,bend=.05):
        a,b=Vector(base),Vector(tip); d=b-a; side=Vector((-d.y,d.x,0)).normalized()*width
        mid=a+d*.55+Vector((0,0,bend))
        self.add(g,[tuple(a),tuple(mid+side),tuple(b),tuple(mid-side),tuple(mid+Vector((0,0,.025)))],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],mat)
    def bake(self):
        for (g,m),(vs,fs) in self.groups.items():
            mesh=bpy.data.meshes.new(g+'_'+m); mesh.from_pydata(vs,[],fs); mesh.materials.append(self.mats[m]); mesh.update()
            ob=bpy.data.objects.new(g+'__'+m,mesh); bpy.context.collection.objects.link(ob)
            if m.startswith('water'):
                for p in mesh.polygons: p.use_smooth=False
            if g=='Tree_canopies':
                for p in mesh.polygons: p.use_smooth=True
        self.groups={}

def cells_along(route):
    result=set()
    for a,b in zip(route,route[1:]):
        n=abs(a[0]-b[0])+abs(a[1]-b[1]); dx=0 if a[0]==b[0] else (1 if b[0]>a[0] else -1); dy=0 if a[1]==b[1] else (1 if b[1]>a[1] else -1)
        for i in range(n+1): result.add((a[0]+dx*i,a[1]+dy*i))
    return result

def palette(B,marsh):
    cols={
      'soil':(.075,.105,.068) if not marsh else (.067,.09,.075),
      'earth_edge':(.055,.065,.046),'edge_layer':(.098,.118,.077),
      'moss0':(.105,.18,.073),'moss1':(.15,.235,.09),'moss2':(.185,.275,.11),
      'grass0':(.10,.20,.13),'grass1':(.17,.30,.14),'grass2':(.25,.34,.13),
      'fern0':(.11,.29,.17),'fern1':(.20,.39,.19),
      'bark0':(.105,.073,.047),'bark1':(.18,.12,.065),'barklight':(.27,.20,.11),
      'wood0':(.23,.19,.105),'wood1':(.31,.265,.155),'wood2':(.38,.325,.205),
      'woodend':(.45,.36,.21),'metal':(.075,.115,.11),
      'stone0':(.255,.29,.235),'stone1':(.32,.35,.27),'stone2':(.39,.405,.31),
      'stone_dark':(.115,.16,.135),'roadsoil':(.20,.225,.15),
      'water_deep':(.035,.115,.10),'water_mid':(.055,.175,.145),'water_edge':(.10,.20,.145),
      'mud':(.15,.16,.095),'reed':(.26,.32,.13),'reed_tip':(.26,.18,.075),
      'cap':(.49,.29,.14),'mushroom':(.71,.55,.31),'rune':(.25,.44,.34),
      'pale':(.57,.59,.41),'leaf0':(.075,.17,.095),'leaf1':(.115,.235,.12),'leaf2':(.18,.29,.13),
    }
    for n,c in cols.items(): B.mat(n,c,rough=.24 if n.startswith('water') else .85,metal=.55 if n=='metal' else 0)
    B.mat('lantern',(1,.46,.11),rough=.5,emit=4)
    B.mat('lantern_dim',(.51,.27,.07),rough=.7,emit=.6)

def terrain(B,marsh):
    B.box('Diorama_earth',(7.5,-5.15,-.33),(15.9,12.1,.64),'earth_edge')
    B.box('Diorama_earth',(7.5,-5.15,-.045),(15.88,12.08,.10),'soil')
    # Exposed thin sediment courses and irregular stone at the front cut.
    for i in range(65):
        x=-.35+i*.24
        B.box('Diorama_strata',(x,-11.18,-.28+B.rng.uniform(-.025,.025)),(.20,.035,.052),'edge_layer')
    for i in range(170):
        x=B.rng.uniform(-.4,15.4); y=B.rng.uniform(-11.1,.7)
        B.blob('Ground_moss',(x,y,.017),(B.rng.uniform(.07,.30),B.rng.uniform(.06,.22),B.rng.uniform(.012,.027)),B.rng.choice(['moss0','moss1','soil']))

def path_tiles(B,mp,marsh,routes):
    bog=set(map(tuple,mp['special'].get('bog',[])))
    for x,y in sorted(routes):
        yy=-y
        if marsh:
            # Shallow bog squares interrupt the timber routes with actual water and mud.
            if (x,y) in bog:
                pool(B,x,y,.51,.51,'Bog_tile')
                for dx,dy in [(-.37,-.32),(.35,.31),(-.32,.33),(.32,-.34)]:
                    B.blob('Bog_stepping_rocks',(x+dx,yy+dy,.035),(.13,.11,.045),'stone_dark')
                continue
            B.box('Walkway_underframe',(x,yy,.017),(.94,.94,.075),'bark0')
            for j in range(6):
                z=.063+B.rng.uniform(-.006,.006)
                B.box('Timber_route',(x,yy-.405+j*.162,z),(.94+B.rng.uniform(-.025,.02),.145,.067),B.rng.choice(['wood0','wood1','wood2']),B.rng.uniform(-.009,.009))
                for side in [-.33,.33]:
                    B.rod('Iron_nails',(x+side,yy-.405+j*.162,z+.034),(x+side,yy-.405+j*.162,z+.039),.013,.013,'metal',6)
                if j%2==0:
                    B.box('Woodgrain',(x+B.rng.uniform(-.15,.15),yy-.405+j*.162,z+.034),(.44,.008,.002),'wood0')
            if (x+y)%4==0:
                for dx,dy in [(-.39,-.37),(.39,.37)]:
                    B.rod('Walkway_piles',(x+dx,yy+dy,-.19),(x+dx,yy+dy,.11),.045,.04,'bark1',7)
        else:
            B.box('Forest_trail',(x,yy,.018),(.99,.99,.04),'roadsoil')
            for row in range(3):
                for col in range(3):
                    px=x-.32+col*.32+B.rng.uniform(-.025,.025); py=yy-.32+row*.32+B.rng.uniform(-.022,.022)
                    B.box('Trail_pavers',(px,py,.041+B.rng.uniform(-.006,.006)),(.285+B.rng.uniform(-.03,.02),.27+B.rng.uniform(-.02,.03),.055),B.rng.choice(['stone0','stone1','stone2']),B.rng.uniform(-.07,.07))
            for i in range(4):
                px=x+B.rng.choice([-.46,.46]); py=yy+B.rng.uniform(-.4,.4)
                B.blob('Trail_moss',(px,py,.055),(.055,.075,.022),'moss1')

def platform(B,x,y,marsh):
    yy=-y
    if marsh:
        for dx in [-.32,.32]:
            for dy in [-.32,.32]: B.rod('Platform_stilts',(x+dx,yy+dy,-.16),(x+dx,yy+dy,.20),.06,.05,'bark1')
        B.box('Platform_base',(x,yy,.124),(.92,.92,.19),'wood0')
        for i in range(5): B.box('Platform_top',(x,yy-.356+i*.178,.218),(.89,.16,.054),'wood2' if i%2 else 'wood1')
        for dx in [-.43,.43]: B.box('Platform_edge',(x+dx,yy,.226),(.046,.94,.038),'woodend')
    else:
        B.box('Deployment_masonry',(x,yy,.105),(.94,.94,.22),'stone_dark')
        for dx in [-.235,.235]:
            for dy in [-.235,.235]: B.box('Deployment_capstones',(x+dx,yy+dy,.217),(.445,.445,.056),'stone2')
        for dx,dy in [(-.43,-.40),(.41,.40)]: B.blob('Platform_moss',(x+dx,yy+dy,.248),(.09,.11,.025),'moss1')
    # Fine inlay keeps center of tile blank for units.
    for dx in [-.33,.33]:
        for dy in [-.33,.33]: B.box('Deployment_inlay',(x+dx,yy+dy,.247),(.08,.032,.006),'rune')

def pool(B,x,y,rx,ry,group='Shallow_pool'):
    yy=-y; N=24
    angles=[TAU*i/N for i in range(N)]
    outer=[(x+math.cos(t)*rx*(1+.09*math.sin(i*4.77)),yy+math.sin(t)*ry*(1+.08*math.sin(i*3.5))) for i,t in enumerate(angles)]
    inner=[(x+(px-x)*.84,yy+(py-yy)*.84) for px,py in outer]
    B.poly(group,outer,.018,'mud'); B.poly(group,inner,.026,'water_deep')
    # Small low triangulated water facets, exportable without renderer-specific effects.
    for i in range(N):
        a=inner[i]; b=inner[(i+1)%N]; mid=(x+rx*.12,yy-ry*.05)
        B.add(group,[(a[0],a[1],.0265),(b[0],b[1],.0265),(mid[0],mid[1],.0265)],[(0,1,2)],'water_mid' if i%5==0 else 'water_deep')
    for i in range(0,N,3):
        px,py=outer[i]
        B.blob('Pool_shores',(px,py,.027),(rx*.14,ry*.11,.045),'moss0')
    for j in range(3):
        px=x+rx*B.rng.uniform(-.55,.55); py=yy+ry*B.rng.uniform(-.5,.5)
        B.box('Water_highlights',(px,py,.029),(.13+rx*.12,.014,.003),'water_edge')

def fern(B,x,y,s=.6):
    yy=-y
    for j in range(7):
        a=j*TAU/7+B.rng.uniform(-.2,.2); length=s*B.rng.uniform(.55,.95)
        base=Vector((x,yy,.05)); tip=base+Vector((math.cos(a)*length,math.sin(a)*length,length*.34))
        B.rod('Fern_stems',base,tip,.008,.002,'fern0',4)
        for k in range(1,6):
            t=k/6; center=base+(tip-base)*t+Vector((0,0,math.sin(t*math.pi)*.09*s)); width=length*.22*(1-t*.7)
            for side in [-1,1]:
                end=center+Vector((math.cos(a+side*.95)*width,math.sin(a+side*.95)*width,width*.12))
                B.leaf('Fern_fronds',center,end,width*.25,'fern1' if j%2 else 'fern0')

def reed(B,x,y,s=.5):
    yy=-y
    for j in range(7):
        a=B.rng.uniform(0,TAU); rad=B.rng.uniform(.015,.13); bx=x+math.cos(a)*rad; by=yy+math.sin(a)*rad
        h=s*B.rng.uniform(.55,1.2); tip=(bx+math.cos(a)*.07,by+math.sin(a)*.07,h)
        B.rod('Marsh_reeds',(bx,by,.03),tip,.008,.004,'reed',4)
        if j%3==0: B.rod('Reed_catkins',tip,(tip[0],tip[1],h+.09),.022,.018,'reed_tip',6)
        B.leaf('Reed_leaves',(bx,by,h*.2),(bx+math.cos(a)*s*.35,by+math.sin(a)*s*.35,h*.65),.035,'grass1')

def mushrooms(B,x,y,s=.14):
    yy=-y
    for j in range(3):
        px=x+B.rng.uniform(-.14,.14); py=yy+B.rng.uniform(-.14,.14); h=s*B.rng.uniform(.6,1.3)
        B.rod('Mushroom_stalks',(px,py,.02),(px,py,h),.018,.013,'mushroom',6)
        B.blob('Mushroom_caps',(px,py,h),(h*.55,h*.55,.04),'cap')

def tree(B,x,y,h,r,marsh=False):
    yy=-y; sway=B.rng.uniform(-.12,.12)
    centers=[(x,yy,.03),(x+.03,yy-.025,h*.28),(x+sway,yy+.035,h*.61),(x+sway+.12,yy,h*.90)]
    rr=[r*.31,r*.22,r*.16,r*.065]
    for i in range(3): B.rod('Cypress_trunks' if marsh else 'Ancient_trunks',centers[i],centers[i+1],rr[i],rr[i+1],'bark1' if i==0 else 'bark0',9)
    for i in range(8):
        a=TAU*i/8+B.rng.uniform(-.2,.2); reach=r*B.rng.uniform(.7,1.2)
        root=(x+math.cos(a)*reach,yy+math.sin(a)*reach,.035)
        elbow=(x+math.cos(a)*r*.4,yy+math.sin(a)*r*.4,.18)
        B.rod('Buttress_roots',root,elbow,.018,r*.09,'bark1',6); B.rod('Buttress_roots',elbow,(x,yy,h*.25),r*.09,r*.08,'bark0',6)
    for i in range(8):
        a=i*2.4; z=h*(.48+.045*i); l=r*B.rng.uniform(.65,1.05)
        start=(x+sway*.4,yy,z); end=(x+math.cos(a)*l,yy+math.sin(a)*l,z+h*.17)
        B.rod('Tree_branches',start,end,r*.065,r*.012,'bark1',6)
        if not marsh or i%3:
            B.crown(end,(r*.71,r*.65,h*.20),B.rng.choice(['leaf0','leaf1','leaf2']),a)
        if marsh and i%2==0:
            for k in range(3):
                px=end[0]+B.rng.uniform(-.18,.18); py=end[1]+B.rng.uniform(-.18,.18)
                B.rod('Hanging_moss',(px,py,end[2]-.07),(px+.025,py,end[2]-B.rng.uniform(.22,.42)),.013,.007,'moss0',4)
    B.crown((x+sway+.12,yy,h*.99),(r*.63,r*.61,h*.20),'leaf1')
    # Surface bark ridges and moss at bases.
    for j in range(7):
        a=j*TAU/7
        B.rod('Bark_ridges',(x+math.cos(a)*r*.28,yy+math.sin(a)*r*.28,.08),(x+math.cos(a)*r*.20,yy+math.sin(a)*r*.20,h*.28),.012,.006,'barklight',4)
    for j in range(3): B.blob('Root_moss',(x+B.rng.uniform(-r*.3,r*.3),yy+B.rng.uniform(-r*.3,r*.3),.09),(.13,.11,.09),'moss1')

def lantern(B,x,y,active=True):
    yy=-y
    B.box('Lamp_foot',(x,yy,.07),(.28,.28,.14),'stone_dark')
    B.rod('Lamp_post',(x,yy,.10),(x,yy,.70),.045,.031,'bark1',8)
    B.box('Lantern_housing',(x,yy,.79),(.22,.22,.28),'metal')
    B.box('Lantern_glass',(x,yy-.004,.79),(.17,.225,.20),'lantern' if active else 'lantern_dim')
    for dx,dy in [(-.105,-.105),(-.105,.105),(.105,-.105),(.105,.105)]: B.box('Lantern_bars',(x+dx,yy+dy,.79),(.025,.025,.27),'metal')
    B.rod('Lantern_cap',(x,yy,.95),(x,yy,1.04),.19,0,'metal',4)
    if active:
        ld=bpy.data.lights.new('Warm_lantern','POINT'); ld.energy=14; ld.color=(1,.51,.18); ld.shadow_soft_size=.45
        ob=bpy.data.objects.new('Warm_lantern',ld); ob.location=(x,yy-.08,.83); bpy.context.collection.objects.link(ob)

def fallen_log(B,x,y,l=1.2,angle=.2):
    d=Vector((math.cos(angle),math.sin(angle),0)); c=Vector((x,-y,.16)); a=c-d*l*.5; b=c+d*l*.5
    B.rod('Fallen_logs',a,b,.15,.12,'bark0',10); B.rod('Log_cut_end',b,b+d*.009,.107,.107,'woodend',10)
    B.rod('Log_heartwood',b+d*.010,b+d*.014,.063,.063,'bark1',10)
    for k in range(5):
        p=a+(b-a)*(k+.5)/5
        B.blob('Log_moss',(p.x,p.y,.285),(.16,.11,.045),'moss1')

def decorate(B,mp,marsh,routes):
    high=set(map(tuple,mp['high'])); special={tuple(p) for v in mp['special'].values() for p in v}; reserved=routes|high|special|{tuple(mp['core'])}
    # Border stones and restrained clumps: all deployment cells/routes remain untouched.
    free=[(x,y) for x in range(15) for y in range(11) if (x,y) not in reserved]
    for x,y in free:
        yy=-y
        for i in range(B.rng.randint(2,5)):
            px=x+B.rng.uniform(-.36,.36); py=yy+B.rng.uniform(-.36,.36)
            B.blob('Ground_cover',(px,py,.035),(B.rng.uniform(.09,.22),B.rng.uniform(.07,.17),B.rng.uniform(.025,.065)),B.rng.choice(['moss0','moss1','soil']))
        if B.rng.random()<.60:
            px=x+B.rng.uniform(-.25,.25); py=y+B.rng.uniform(-.25,.25)
            if marsh: reed(B,px,py,B.rng.uniform(.23,.43))
            else: fern(B,px,py,B.rng.uniform(.24,.40))
        if B.rng.random()<.26:
            B.blob('Weathered_boulders',(x+B.rng.uniform(-.2,.2),yy,.09),(.25,.18,.14),'stone_dark')
        if B.rng.random()<.11: mushrooms(B,x+.22,y+.18,.12)
    # Deliberate silhouette composition; canopy projection stays above nearby roads.
    if not marsh:
        for x,y,h,r in [(.25,5.1,2.35,.72),(.20,7.1,1.90,.62),(6.25,2.3,2.1,.77),(8.2,2.15,2.45,.8),(10.3,2.25,2.05,.77),(14.35,1.75,2.3,.85),(14.35,8.8,2.1,.69),(5.5,10.4,1.2,.47)]: tree(B,x,y,h,r)
        for x,y in mp['special']['lamps']: lantern(B,x,y,False)
        # Additional fixed environment lights sit away from mechanic lamp cells.
        lantern(B,1.4,8.0,True); lantern(B,10.4,9.65,True)
        fallen_log(B,6.1,9.9,1.25,.15); fallen_log(B,12.8,1.4,1.05,-.25)
        # Ruined retaining wall above the inner forest.
        for j in range(10):
            x=5.45+j*.55
            B.box('Ruined_wall',(x,-.2,.13),(.51,.32,.25),'stone0')
            if j%3: B.box('Ruined_wall',(x+.08,-.2,.33),(.48,.31,.16),'stone_dark')
            B.blob('Wall_moss',(x,-.23,.40 if j%3 else .26),(.27,.21,.04),'moss1')
    else:
        # Secondary pools in unused cells; special pools are created by the route builder.
        for x,y,rx,ry in [(1.2,5.0,.88,.92),(7.0,.4,1.12,.61),(7,9.2,.78,.55),(11.7,8.2,1.3,.8),(13.9,1.2,.77,.65),(.2,.1,.55,.50)]:
            pool(B,x,y,rx,ry)
            for j in range(5):
                a=j*TAU/5; reed(B,x+math.cos(a)*rx*1.03,y+math.sin(a)*ry*1.03,.38)
        for x,y,h,r in [(.5,6.7,2.05,.63),(7.2,1.35,1.85,.67),(11.8,1.25,2.0,.65),(14.35,8.9,1.85,.63)]: tree(B,x,y,h,r,True)
        lantern(B,1.4,1.0,True); lantern(B,7.6,9.8,True); lantern(B,12.3,2.0,True)
        fallen_log(B,1.3,7.7,1.1,.2); fallen_log(B,11.4,9.75,1.45,-.20)
        # Abandoned short landing, safely away from route network.
        for i in range(7): B.box('Old_landing',(11.3,-7.6-i*.17,.09),(.85,.15,.09),'wood0' if i%2 else 'wood1',.02)
        for x in [10.9,11.7]:
            for y in [-7.6,-8.62]: B.rod('Old_landing_posts',(x,y,-.1),(x,y,.30),.05,.04,'bark1',7)

def lighting_and_camera(B,mp):
    scene=bpy.context.scene
    scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=64; scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED'; scene.render.threads=4
    scene.render.resolution_x=960; scene.render.resolution_y=550; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'; scene.render.film_transparent=False
    scene.world.color=(.035,.05,.045); scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.055,.09,.085,1); scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
    scene.view_settings.view_transform='AgX'; scene.view_settings.look='AgX - Medium High Contrast'; scene.view_settings.exposure=.55
    def area(name,loc,energy,color,size,target):
        l=bpy.data.lights.new(name,'AREA'); l.energy=energy; l.color=color; l.shape='DISK'; l.size=size
        o=bpy.data.objects.new(name,l); o.location=loc; o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler(); scene.collection.objects.link(o)
    area('Soft_moon_key',(-3,-1,10),1550,(.76,.86,.79),8,(7,-5,0))
    area('Cool_canopy_fill',(12,5,7),1000,(.30,.58,.66),9,(7,-4,0))
    area('Warm_front_fill',(5,-13,5),500,(.85,.67,.40),7,(7,-5,0))
    sine=44/60; cos=math.sqrt(1-sine*sine); target=Vector((7.5,-5.227272727,0)); offset=Vector((0,-20,20*sine/cos))
    camdata=bpy.data.cameras.new('Interface_orthographic'); camdata.type='ORTHO'; camdata.ortho_scale=16
    cam=bpy.data.objects.new('Interface_orthographic',camdata); cam.location=target+offset; cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); scene.collection.objects.link(cam); scene.camera=cam
    bpy.context.view_layer.update()
    errors=[]; checks=[]
    for x,y in [(0,0),(14,10),(7,5)]+[tuple(t) for t in mp['high']]:
        v=world_to_camera_view(scene,cam,Vector((x,-y,0))); actual=(v.x*960,(1-v.y)*550); expected=(30+60*x,45+44*y)
        err=max(abs(actual[i]-expected[i]) for i in [0,1]); errors.append(err); checks.append({'tile':[x,y],'expected':expected,'actual':actual,'max_error_px':err})
    if max(errors)>.001: raise RuntimeError('Projection mismatch '+str(checks))
    return {'camera':{'ortho_scale':16,'location':list(cam.location),'target':list(target),'elevation_degrees':math.degrees(math.asin(sine))},'checks':checks,'max_error_px':max(errors)}

def build(mapid):
    mp=next(m for m in json.loads((ROOT/'data/design.json').read_text())['maps'] if m['id']==mapid)
    marsh=mapid=='marsh'; B=Builder(82021 if marsh else 49037); palette(B,marsh); routes=set()
    for route in mp['routes'].values(): routes|=cells_along(route)
    terrain(B,marsh); path_tiles(B,mp,marsh,routes)
    for x,y in mp['high']: platform(B,x,y,marsh)
    decorate(B,mp,marsh,routes); B.bake(); projection=lighting_and_camera(B,mp)
    out=ROOT/'art_source/blender'/mapid; out.mkdir(parents=True,exist_ok=True)
    renderpath=ROOT/'assets/hd/maps'/mapid/'background.png'; renderpath.parent.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene; scene.render.filepath=str(renderpath)
    projection.update({'map':mapid,'routes':len(routes),'platforms':len(mp['high']),'mesh_objects':len([o for o in scene.objects if o.type=='MESH']),'vertices':sum(len(o.data.vertices) for o in scene.objects if o.type=='MESH'),'samples':scene.cycles.samples,'render':str(renderpath.relative_to(ROOT))})
    (out/'projection_validation.json').write_text(json.dumps(projection,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(mapid+'.blend')))
    bpy.ops.export_scene.gltf(filepath=str(out/(mapid+'.glb')),export_format='GLB',use_selection=False,export_cameras=False,export_lights=False,export_apply=True)
    print('MODEL_READY',mapid,projection,flush=True)
    bpy.ops.render.render(write_still=True)
    print('RENDER_READY',mapid,renderpath,flush=True)

if __name__=='__main__':
    arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['forest','marsh']
    for mapid in arg:
        if mapid not in ['forest','marsh']: raise ValueError('Only forest/marsh owned by this generator')
        build(mapid)
