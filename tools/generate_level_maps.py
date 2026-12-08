#!/usr/bin/env python3
"""Author the 25 fixed tactical layouts without changing combat balance data.

Routes are hand-authored waypoints. Platform selection is deterministic and
spreads support positions around the paths; it never adds a road or changes one.
"""
from pathlib import Path
import copy, json

ROOT = Path(__file__).resolve().parents[1]
DESIGN = json.loads((ROOT / 'data/design.json').read_text())

# Each entry is (localized layout names, localized brief, cores, ground paths).
# These are different defensive arrangements, not rotated/mirrored copies.
LAYOUTS = {
 '1-2': ('回声折返','Echo Switchback','矿道绕过中央岩壁，敌军从东侧折返西部树心。','The mine bends around a central rock wall. Enemies enter from the east and turn toward the western heart.',[(1,5)],{'A':[(14,2),(10,2),(10,8),(5,8),(5,5),(1,5)]}),
 '1-3': ('北井升道','North Shaft','两条矿道向北汇流，留意右侧空袭与上方核心。','Two mine passages converge northward. Cover the upper heart and the aerial approach from the east.',[(7,0)],{'A':[(0,8),(3,8),(3,4),(7,4),(7,0)],'B':[(14,9),(11,9),(11,2),(7,2),(7,0)]}),
 '1-4': ('双矿脉防线','Twin Veins','三条矿道分别通向东西两座树心，中央入口可威胁东线。','Three mine lanes threaten two separate hearts. The central entrance reinforces the eastern approach.',[(2,5),(12,5)],{'A':[(0,1),(5,1),(5,5),(2,5)],'B':[(14,9),(9,9),(9,5),(12,5)],'C':[(7,0),(7,3),(10,3),(10,5),(12,5)]}),
 '1-5': ('晶厅围攻','Crystal Hall','守住中央晶厅；东西两翼与南部支道同时向树心汇合。','Hold the central crystal hall. Eastern, western and southern lanes converge around the heart.',[(7,6)],{'A':[(0,2),(3,2),(3,6),(7,6)],'B':[(14,3),(11,3),(11,6),(7,6)],'C':[(7,10),(7,8),(5,8),(5,6),(7,6)]}),
 '2-2': ('南岸渡口','Southern Landing','木栈道在南岸汇合，湿地中段需要远程交叉掩护。','The boardwalks merge at the southern bank. Cross-cover the wet middle sections with ranged units.',[(6,10)],{'A':[(0,2),(4,2),(4,6),(6,6),(6,10)],'B':[(14,5),(10,5),(10,8),(6,8),(6,10)]}),
 '2-3': ('回潮三汊','Tidal Forks','三路泥潮涌向西岸，两条下路共享最后的干燥阻挡点。','Three muddy approaches reach the western bank. The lower routes share their final dry blocking point.',[(0,5)],{'A':[(14,1),(8,1),(8,4),(3,4),(3,5),(0,5)],'B':[(14,9),(11,9),(11,6),(3,6),(3,5),(0,5)],'C':[(7,10),(7,6),(3,6),(3,5),(0,5)]}),
 '2-4': ('双岛守望','Two-Island Watch','北岛与南岛各有树心。三条栈道分流，医疗需要分别照顾两线。','Each island shelters a heart. Three boardwalks split the attack; plan healing coverage on both fronts.',[(3,3),(11,7)],{'A':[(0,7),(3,7),(3,3)],'B':[(14,2),(11,2),(11,7)],'C':[(7,0),(7,3),(3,3)]}),
 '2-5': ('涡心水庭','Whirlpool Court','树心位于沼泽中央，三面接敌；不要把所有阻挡者放在同一路。','The heart lies in the center of the marsh, exposed from three sides. Spread your blockers across the approaches.',[(7,5)],{'A':[(0,1),(3,1),(3,5),(7,5)],'B':[(14,9),(10,9),(10,5),(7,5)],'C':[(14,2),(8,2),(8,5),(7,5)]}),
 '3-2': ('西北归灯','Northwest Lantern','林径向西北高地回折，照亮交汇处能同时监视两路。','The forest paths turn toward the northwest. Lighting the junction reveals both approaches.',[(2,1)],{'A':[(14,8),(9,8),(9,4),(5,4),(5,1),(2,1)],'B':[(0,9),(2,9),(2,6),(5,6),(5,1),(2,1)]}),
 '3-3': ('南林三径','Three Southern Paths','三路狼群围向南部树心，东侧短道尤其需要及时阻挡。','Three wolf paths converge on the southern heart. The short eastern approach needs an early blocker.',[(7,9)],{'A':[(0,3),(5,3),(5,6),(7,6),(7,9)],'B':[(14,1),(11,1),(11,6),(7,6),(7,9)],'C':[(14,9),(11,9),(11,8),(7,8),(7,9)]}),
 '3-4': ('林间双誓','Twin Forest Oaths','两座林间树心分处东西。点亮灵灯，防备中央纵道的突入。','Two hearts stand on opposite sides of the woods. Light the lanterns and watch the central north-south approach.',[(3,5),(11,5)],{'A':[(0,0),(6,0),(6,3),(3,3),(3,5)],'B':[(14,10),(8,10),(8,7),(11,7),(11,5)],'C':[(7,0),(7,4),(11,4),(11,5)]}),
 '3-5': ('月下环围','Moonlit Encirclement','敌军绕林形成交错包围；中央高台可以向多条路线提供支援。','The paths weave around the grove. Central platforms can support several lanes, but no single facing covers everything.',[(7,5)],{'A':[(0,2),(4,2),(4,8),(7,8),(7,5)],'B':[(14,8),(10,8),(10,2),(7,2),(7,5)],'C':[(0,9),(2,9),(2,6),(7,6),(7,5)]}),
 '4-2': ('北墓归途','Northern Procession','两支亡灵队伍绕过墓群，在北部树心前会合。','Two spectral processions wind around the graves and meet before the northern heart.',[(7,1)],{'A':[(0,9),(3,9),(3,5),(7,5),(7,1)],'B':[(14,8),(11,8),(11,3),(7,3),(7,1)]}),
 '4-3': ('西陵三门','Three Cemetery Gates','三座墓门通向西侧核心，长短路线交错，先处理最接近树心的敌人。','Three cemetery gates lead west. Routes have different lengths; prioritize enemies closest to the heart.',[(1,8)],{'A':[(14,1),(10,1),(10,4),(6,4),(6,8),(1,8)],'B':[(14,9),(9,9),(9,7),(4,7),(4,8),(1,8)],'C':[(0,1),(2,1),(2,5),(4,5),(4,8),(1,8)]}),
 '4-4': ('双碑守夜','Vigil of Two Stones','北部与南部各有一座树心；哀歌石碑会削弱邻近防线的治疗。','Northern and southern hearts must both survive. Mourning stones weaken healing near each front.',[(4,2),(10,8)],{'A':[(0,8),(4,8),(4,2)],'B':[(14,2),(10,2),(10,8)],'C':[(7,0),(7,5),(10,5),(10,8)]}),
 '4-5': ('寂庭围城','Silent Court Siege','三条归魂道在南侧庭院收束，留意从下方快速接近的亡灵。','Three spirit roads converge in the southern court. Watch the quick approach from below.',[(7,7)],{'A':[(0,1),(3,1),(3,6),(7,6),(7,7)],'B':[(14,1),(11,1),(11,7),(7,7)],'C':[(0,10),(7,10),(7,7)]}),
 '5-2': ('南端封印','Southern Seal','裂隙道路向南收束，交汇前的高台适合远程接力。','Rift roads converge southward. Platforms before the junction allow ranged units to cover one another.',[(8,10)],{'A':[(0,1),(5,1),(5,4),(8,4),(8,10)],'B':[(14,2),(11,2),(11,7),(8,7),(8,10)]}),
 '5-3': ('逆流断根','Against the Darkroot','三条裂隙道路折向西部树心；长路绕行，西南捷径则直接威胁后方。','Three rift roads turn west. Long detours contrast with a southwest shortcut that threatens the rear.',[(0,4)],{'A':[(14,0),(10,0),(10,4),(6,4),(6,7),(2,7),(2,4),(0,4)],'B':[(14,10),(8,10),(8,8),(4,8),(4,4),(0,4)],'C':[(0,10),(1,10),(1,6),(2,6),(2,4),(0,4)]}),
 '5-4': ('双印界门','Twin Rift Seals','两座封印分处东西，三路敌军交错推进；分配阻挡与治疗后再补输出。','Two seals stand east and west. Three enemy lanes cross the field; establish blocking and healing on both fronts.',[(3,6),(11,4)],{'A':[(0,0),(6,0),(6,3),(3,3),(3,6)],'B':[(14,10),(8,10),(8,7),(11,7),(11,4)],'C':[(14,1),(9,1),(9,4),(11,4)]}),
 '5-5': ('三誓终阵','Three Oaths Stand','三座树心共同维系最终封印。三路交错但目标不同，任何一座失守都会失败。','Three hearts sustain the final seal. Their lanes cross but end at different hearts; losing any heart means defeat.',[(3,4),(7,7),(11,4)],{'A':[(0,9),(1,9),(1,2),(5,2),(5,4),(3,4)],'B':[(0,0),(7,0),(7,3),(9,3),(9,7),(7,7)],'C':[(14,9),(13,9),(13,1),(9,1),(9,4),(11,4)]}),
}

FIRST_NAMES = [('洞口汇流','Cave Confluence'),('初入湿地','Mire Crossing'),('长夜林径','Nightwood Paths'),('旧墓来信','Old Cemetery'),('黯根前哨','Darkroot Outpost')]

def expanded(points):
    result=[]
    for a,b in zip(points,points[1:]):
        assert a[0]==b[0] or a[1]==b[1],(a,b)
        dx=(b[0]>a[0])-(b[0]<a[0]);dy=(b[1]>a[1])-(b[1]<a[1])
        for n in range(abs(b[0]-a[0])+abs(b[1]-a[1])):result.append((a[0]+n*dx,a[1]+n*dy))
    return result+[tuple(points[-1])]

def dist(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])

def platforms(routes,cores,count=10):
    road={c for route in routes.values() for c in expanded(route)}
    entrances={tuple(route[0]) for route in routes.values()}
    choices=[(x,y) for y in range(1,10) for x in range(1,14) if (x,y) not in road and (x,y) not in cores and all(dist((x,y),c)>1 for c in entrances)]
    chosen=[]
    # A late-lane support position for every separate heart.
    for core in cores:
        candidates=[c for c in choices if dist(c,core)<=4]
        if candidates:
            best=max(candidates,key=lambda c:(sum(dist(c,p)<=2 for p in road)-dist(c,core)*.3,-c[1],-c[0]))
            chosen.append(best);choices.remove(best)
    while len(chosen)<count and choices:
        def score(c):
            cover=sum(1 if dist(c,p)<=2 else .2 if dist(c,p)==3 else 0 for p in road)
            spread=min((dist(c,p) for p in chosen),default=9)
            return cover+min(spread,5)*1.5-sum(max(0,3-dist(c,p))*3 for p in chosen),-c[1],-c[0]
        best=max(choices,key=score);chosen.append(best);choices.remove(best)
    return chosen

def choose_devices(routes,high,cores,count):
    road={c for route in routes.values() for c in expanded(route)}
    candidates=[(x,y) for y in range(1,10) for x in range(1,14) if (x,y) not in road|set(high)|set(cores) and min(dist((x,y),p) for p in road)<=2]
    chosen=[]
    for _ in range(count):
        best=max(candidates,key=lambda c:(sum(dist(c,p)<=2 for p in road)+min((dist(c,p) for p in chosen),default=0)*.8,-c[1],-c[0]))
        chosen.append(best);candidates.remove(best)
    return chosen

def make_air(cores,index):
    paths={}
    starts=[(14,0),(0,0),(7,0)] if index%2 else [(0,10),(14,0),(7,10)]
    for i,core in enumerate(cores):
        start=starts[i]
        if start==core:start=(14,10)
        mid=(core[0],start[1])
        points=[start]+([] if mid in [start,core] else [mid])+[core]
        paths['AIR' if i==0 else 'AIR_'+str(i+1)]=points
    return paths

def build():
    levels={}
    for stage in DESIGN['stages']:
        stage_id=stage['id'];chapter=int(stage_id.split('-')[0]);local=int(stage_id.split('-')[1])
        base=copy.deepcopy(DESIGN['maps'][chapter-1]);theme=base['id']
        if local==1:
            base['layout_id']=stage_id;base['layout_name_zh'],base['layout_name_en']=FIRST_NAMES[chapter-1]
            base['summary_zh']='沿两条既有林径守住东侧树心，熟悉本章地形机制与高台位置。'
            base['summary_en']='Defend the eastern heart along two established paths. Learn this chapter’s terrain and platform positions.'
            base['cores']=[{'id':'I','cell':base['core']}]
            base['route_cores']={key:'I' for key in [*base['routes'],'AIR']}
            base['air_routes']={'AIR':base['air']}
            levels[stage_id]=base;continue
        zh,en,summary_zh,summary_en,cores,routes=LAYOUTS[stage_id]
        highs=platforms(routes,cores,12 if len(routes)>=3 else 10)
        special={}
        if theme=='cave':special={'veins':[highs[2],highs[6]],'lamps':[]}
        elif theme=='marsh':
            bog=[]
            for route in routes.values():
                road=expanded(route)
                for ratio in [.38,.62]:
                    cell=road[int((len(road)-1)*ratio)]
                    if cell not in bog and cell not in cores:bog.append(cell)
            special={'bog':bog[:5]+[highs[1]],'lamps':[]}
        elif theme=='forest':special={'lamps':choose_devices(routes,highs,cores,3)}
        elif theme=='grave':special={'totems':choose_devices(routes,highs,cores,2)}
        else:special={'fissures':[highs[1],highs[6],expanded(routes['A'])[len(expanded(routes['A']))//2]]}
        air=make_air(cores,chapter+local)
        route_cores={}
        for name,path in {**routes,**air}.items():
            route_cores[name]=['I','II','III'][cores.index(tuple(path[-1]))]
        if len(cores)>1:
            summary_zh+=' 每座树心独立承伤，任意一座归零即失败。'
            summary_en+=' Each heart has independent integrity; any heart falling ends the defense.'
        base.update(layout_id=stage_id,layout_name_zh=zh,layout_name_en=en,summary_zh=summary_zh,summary_en=summary_en,
            core=cores[0],cores=[{'id':['I','II','III'][i],'cell':c} for i,c in enumerate(cores)],
            routes=routes,air=air['AIR'],air_routes=air,route_cores=route_cores,high=highs,special=special)
        levels[stage_id]=base
    return levels

def validate(levels):
    signatures=set()
    for key,m in levels.items():
        cores={tuple(c['cell']) for c in m['cores']}
        highs=set(map(tuple,m['high']))
        road={p for route in m['routes'].values() for p in expanded(route)}
        assert not highs&road,(key,'road/platform collision')
        assert not highs&cores,(key,'core/platform collision')
        assert len(highs)==len(m['high'])
        for name,path in {**m['routes'],**m['air_routes']}.items():
            cells=expanded(path)
            assert all(0<=x<15 and 0<=y<11 for x,y in cells),(key,name,'bounds')
            assert cells[-1] in cores,(key,name,'target')
            assert not cores&set(cells[:-1]),(key,name,'passes through another core')
            assert len(cells)==len(set(cells)),(key,name,'self crossing')
            assert m['route_cores'][name] in [c['id'] for c in m['cores']]
        signature=json.dumps([m['routes'],m['cores'],m['high']],sort_keys=True)
        assert signature not in signatures,(key,'duplicate layout')
        signatures.add(signature)
    return {'layouts':len(levels),'distinct':len(signatures),'multicore':[k for k,m in levels.items() if len(m['cores'])>1],'three_lane':[k for k,m in levels.items() if len(m['routes'])>=3]}

if __name__=='__main__':
    levels=build();report=validate(levels)
    (ROOT/'data/level_maps.json').write_text(json.dumps(levels,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))
