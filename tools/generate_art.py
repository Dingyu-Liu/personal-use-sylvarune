#!/usr/bin/env python3
"""Original deterministic pixel art for SylvaRune Forest Defense. Pillow only."""
from PIL import Image,ImageDraw,ImageEnhance
from pathlib import Path
import json,random,math,hashlib
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'assets/art'; OUT.mkdir(parents=True,exist_ok=True)
DATA=json.loads((ROOT/'data/design.json').read_text())
INK='#102421'; SKIN='#d9b88b'; LIGHT='#f4dfb3'; GOLD='#c7a45f'
manifest=[]
def save(im,path,id=None,**extra):
 p=OUT/path;p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
 manifest.append(dict(id=id or path,path='assets/art/'+path,size=list(im.size),source='tools/generate_art.py',license='Original project artwork; no third-party image assets',sha256=hashlib.sha256(p.read_bytes()).hexdigest(),**extra))
def canvas(size=(48,64)):return Image.new('RGBA',size)
def poly(d,pts,c,outline=INK):d.polygon(pts,fill=c,outline=outline)
def line(d,pts,c,w=1):d.line(pts,fill=c,width=w)
def rect(d,box,c):d.rectangle(box,fill=c)
def crystal(d,x,y,c='#8fcfc3',s=1):
 poly(d,[(x,y-6*s),(x+4*s,y-2*s),(x+3*s,y+4*s),(x,y+7*s),(x-4*s,y+2*s),(x-3*s,y-3*s)],c)
 line(d,[(x,y-4*s),(x,y+5*s)],'#e3eee0',s);line(d,[(x+1,y),(x+3*s,y-2*s)],'#5c9eaa',s)
def rune(d,x,y,c=GOLD):line(d,[(x,y-4),(x,y+5)],c);line(d,[(x-3,y-2),(x,y+1),(x+3,y-2)],c);line(d,[(x-2,y+2),(x,y+4),(x+2,y+2)],c)
def wing(d,x,y,flip=False,col='#a38c6a',phase=0):
 pts=[(0,0),(-8,-9-phase),(-14,-12-phase),(-12,-3),(-7,4),(-2,8)]
 pts=[(x+(-a if flip else a),y+b)for a,b in pts];poly(d,pts,col)
 for k in range(3):line(d,[(x+(-1 if flip else 1)*(-3-k*3),y+3-k*3),(x+(-1 if flip else 1)*(-9-k*2),y-5-k*2-phase)],'#d0bd93')
def shadow(d,w=16):d.ellipse((24-w,55,24+w,60),fill='#0a191ba0')
HERO={
'A1':dict(hair='#758f76',cloth='#455e43',trim='#b7aa6b',weapon='bow',wing=True),
'A2':dict(hair='#a65b37',cloth='#794c37',trim='#dc9d55',weapon='firebow',elf=True,braid=True),
'A3':dict(hair='#d0d9cb',cloth='#9bafa5',trim='#72b4c0',weapon='crossbow',goggle=True),
'F1':dict(hair='#9f513b',cloth='#41684d',trim='#ccaa61',weapon='lantern',robe=True,curly=True),
'F2':dict(hair='#adcbd2',cloth='#39767a',trim='#9dd4d4',weapon='crystal',elf=True,robe=True,braid=True),
'F3':dict(hair='#293f3c',cloth='#5b6a64',trim='#c39459',weapon='thunder',dwarf=True,beard=True,goggle=True),
'D1':dict(hair='#98643c',cloth='#486d58',trim='#ae965c',weapon='tower',dwarf=True,beard=True,armor=True),
'D2':dict(hair='#d1d4bf',cloth='#4c6d59',trim='#d4d4b2',weapon='shield',armor=True),
'D3':dict(hair='#788882',cloth='#48534c',trim='#a4a58d',weapon='stone',wolf=True,large=True,armor=True),
'W1':dict(hair='#8a8772',cloth='#496c4f',trim='#92c3a2',weapon='dual',wolf=True),
'W2':dict(hair='#a96039',cloth='#745c43',trim='#ca974e',weapon='axe',dwarf=True,beard=True,braid=True),
'W3':dict(hair='#b5b69d',cloth='#52705c',trim='#ceb77a',weapon='spear',wing=True),
'H1':dict(hair='#bea46a',cloth='#b5c7a3',trim='#689e6d',weapon='leaf',elf=True,robe=True,braid=True),
'H2':dict(hair='#b98754',cloth='#536b4f',trim='#e7bc6c',weapon='medicine',fox=True),
'H3':dict(hair='#ada27f',cloth='#526c52',trim='#e6cc82',weapon='candle',robe=True,curly=True),
'S1':dict(hair='#40777a',cloth='#719c75',trim='#d1d2a0',weapon='chime',fox=True),
'S2':dict(hair='#254d40',cloth='#56765d',trim='#bcbd7d',weapon='disc',elf=True),
'S3':dict(hair='#708697',cloth='#3e6f6d',trim='#c5c294',weapon='compass',robe=True),
}
def weapon(d,kind,c,phase=0):
 x=36; y=35-(phase if phase<3 else 6-phase)
 if kind in ('bow','firebow'):
  line(d,[(37,18),(42,23),(44,31),(42,40),(37,47)],INK,3);line(d,[(37,18),(41,24),(42,33),(40,41),(37,47)],c,2);line(d,[(37,18),(37,47)],'#d8d0ad');line(d,[(30,33),(46,33)],'#bbac7c');poly(d,[(45,31),(47,33),(44,35)],'#c3d5b6')
  if kind=='firebow':poly(d,[(43,33),(45,28),(45,31),(47,33),(44,35)],'#e4a354')
 elif kind=='crossbow':
  poly(d,[(29,29),(42,32),(43,37),(30,35)],'#526d70');line(d,[(36,24),(36,44)],'#b5d7d4',3);line(d,[(29,26),(36,23),(43,27)],c,2);line(d,[(30,35),(43,35)],'#d9e3d0');rect(d,(32,31,33,33),'#94e0da')
 elif kind in ('tower','shield','stone'):
  w=10 if kind!='shield' else 8
  pts=[(29,27),(29+w,25),(44,29),(43,48),(36,54),(28,48)]
  if kind=='stone':pts=[(28,23),(37,22),(37,26),(43,25),(45,46),(36,55),(27,49)]
  poly(d,pts,'#3c5c51' if kind!='stone' else '#485b57');line(d,pts+[pts[0]],c,2);poly(d,[(31,29),(35,28),(35,49),(31,46)],'#6c8a68',None);rune(d,37,38,c);line(d,[(11,31),(12,48)],'#858f7a',3);poly(d,[(8,27),(16,27),(17,33),(7,34)],c)
 elif kind=='dual':
  poly(d,[(12,33),(7,29),(3,21),(4,38),(10,44),(13,41)],'#acbdad');line(d,[(9,39),(13,44)],c,2);poly(d,[(33,35),(40,30),(44,22),(44,39),(39,46),(34,42)],'#cbd6bf');line(d,[(33,40),(38,45)],c,2)
 elif kind=='axe':
  line(d,[(31,51),(39,18)],'#503f30',4);line(d,[(31,51),(39,18)],'#bd9765',2);poly(d,[(38,18),(43,13),(46,15),(46,28),(40,29),(36,24),(31,29),(26,25),(29,16),(34,15)],'#789083');line(d,[(29,16),(27,24),(31,27)],'#e5a164',2);line(d,[(44,15),(45,25),(41,27)],'#eac180',2)
 elif kind in ('spear','thunder'):
  line(d,[(34,55),(39,12)],'#594d35',3);line(d,[(34,55),(39,12)],c)
  if kind=='spear':poly(d,[(40,5),(42,14),(38,20),(36,15)],'#b9cec0');line(d,[(37,21),(42,24)],c,2)
  else:
   line(d,[(37,22),(31,17),(30,11)],c,2);line(d,[(38,18),(43,14),(44,10)],c,2);crystal(d,38,14,'#80c6d0');line(d,[(34,10),(37,6),(38,10),(41,7)],'#d5de9f')
 elif kind=='medicine':
  poly(d,[(7,31),(16,28),(18,47),(8,49)],'#745d39');rect(d,(8,32,14,35),'#d0b878');rect(d,(10,38,15,43),'#345b42');line(d,[(11,38),(11,43)],'#9ab783');d.ellipse((36,32,42,41),fill='#92c7b1',outline=INK);rect(d,(37,29,40,33),c);line(d,[(34,46),(38,40)],SKIN,3)
 elif kind in ('disc','compass'):
  d.ellipse((31,31,46,45),fill='#5c7361',outline=c);d.ellipse((34,34,43,43),fill='#2a4f47',outline='#9bb58d');rune(d,39,38,'#dbd499');
  if kind=='disc':
   for x0,y0 in [(37,29),(30,35),(39,43),(43,36)]:poly(d,[(x0,y0),(x0+3,y0-2),(x0+5,y0+1),(x0+2,y0+3)],'#8daf79')
  else:poly(d,[(39,32),(41,39),(38,44),(37,38)],'#c6d9d0');line(d,[(8,49),(10,20)],c,2)
 else:
  line(d,[(37,52),(38,16)],'#514934',3);line(d,[(37,51),(38,16)],c)
  if kind=='lantern':
   line(d,[(38,17),(43,17),(43,22)],c,2);poly(d,[(39,22),(46,22),(47,33),(39,33)],'#644e30');rect(d,(41,24,44,30),'#e2c274');rect(d,(42,25,43,29),'#fff1b5');line(d,[(40,21),(45,21)],c)
  elif kind=='crystal':crystal(d,38,15,c);line(d,[(34,24),(42,24)],'#dce7df')
  elif kind=='leaf':
   line(d,[(38,20),(32,15),(34,9)],c,2);poly(d,[(38,17),(40,9),(45,7),(43,15)],'#8cbd85');crystal(d,38,17,'#c5e3a6')
  elif kind=='candle':
   line(d,[(38,24),(32,18),(32,12)],c,2);line(d,[(38,24),(44,18),(44,12)],c,2)
   for xx in (32,38,44):rect(d,(xx-1,11,xx+1,18),'#d9d2b0');poly(d,[(xx,6),(xx+2,10),(xx,13),(xx-2,10)],'#f4d48b')
  elif kind=='chime':
   line(d,[(30,17),(44,17)],c,2)
   for xx,hh in [(31,8),(36,12),(41,7)]:line(d,[(xx,18),(xx,18+hh)],'#cbd6b2');rect(d,(xx-1,21+hh,xx+1,23+hh),'#a9d9cc')

def hero(cid,direction=0,frame=0,state='idle'):
 h=HERO[cid];im=canvas();d=ImageDraw.Draw(im);shadow(d,17 if h.get('large') else 13)
 bob=([0,0,-1,-1,0,0][frame%6] if state=='idle' else [0,-1,-2,-1,1,0][frame%6]);dy=3 if h.get('dwarf') else (-2 if h.get('large')else 0)
 # All anatomical source layers are on integer pixels; translate the body, leave shadow fixed.
 body=canvas();d=ImageDraw.Draw(body); cloth=h['cloth'];hair=h['hair'];trim=h['trim'];dw=3 if h.get('large')or h.get('dwarf')else 0
 if h.get('wing'):
  wing(d,17,31,col='#8a7657' if cid=='A1'else'#b8b39a',phase=frame%3);wing(d,31,31,True,col='#8a7657' if cid=='A1'else'#b8b39a',phase=frame%3)
 if h.get('fox'):
  for tx in (10,35):poly(d,[(tx,42),(tx-5,48),(tx-3,55),(tx+4,53),(tx+5,45)],hair);poly(d,[(tx-5,48),(tx-3,55),(tx+2,53)],'#d1c5a1')
 poly(d,[(16-dw,29),(29+dw,28),(35+dw,46),(30+dw,52),(14-dw,51),(10-dw,45)],cloth)
 poly(d,[(14-dw,32),(17,32),(16,49),(12-dw,47)],'#284f40',None);line(d,[(14-dw,31),(29+dw,30),(33+dw,46)],trim)
 poly(d,[(18,46),(24,46),(23,56),(18,57),(16,55)],'#4b5145');poly(d,[(26,46),(31,46),(32,55),(28,57),(25,54)],'#3b483e');rect(d,(16,54,23,57),'#665c43');rect(d,(27,54,33,57),'#726548');line(d,[(17,54),(22,54)],trim)
 if h.get('robe'):
  poly(d,[(16,36),(30,36),(34,55),(28,57),(23,54),(18,57),(12,54)],cloth);line(d,[(16,50),(16,54),(20,55)],trim);line(d,[(29,46),(31,54)],trim);line(d,[(23,37),(22,52)],'#244c40')
 if h.get('armor'):
  poly(d,[(15-dw,29),(24,31),(32+dw,29),(32+dw,40),(24,44),(14-dw,39)],'#657b69');line(d,[(16-dw,29),(24,33),(31+dw,29)],'#b8b794',2);line(d,[(24,33),(24,42)],trim);rect(d,(13-dw,28,17,32),trim);rect(d,(29,28,33+dw,32),trim)
 # collar, head and varied ears
 poly(d,[(18,25),(28,25),(31,31),(24,34),(16,30)],trim)
 if h.get('elf'):
  poly(d,[(17,20),(10,16),(13,24),(19,25)],SKIN);poly(d,[(29,20),(35,17),(34,23),(28,25)],SKIN)
 if h.get('wolf')or h.get('fox'):
  poly(d,[(16,18),(15,8),(22,14)],hair);poly(d,[(26,14),(33,8),(32,22)],hair);line(d,[(17,15),(18,11),(21,15)],'#c4ab8b');line(d,[(28,15),(31,11),(31,17)],'#d4b793')
 poly(d,[(17,15),(24,12),(31,16),(32,24),(28,30),(21,30),(16,25)],hair if h.get('wolf')else SKIN)
 poly(d,[(18,17),(23,15),(29,17),(29,25),(26,28),(20,26)],'#b9af8c' if h.get('wolf')else'#e4c59a',None)
 poly(d,[(15,18),(17,12),(25,10),(31,14),(32,20),(28,18),(26,14),(22,17),(18,17),(17,22)],hair);line(d,[(18,13),(24,12),(28,14)],'#c4b994' if hair!='#293f3c'else'#64786a')
 if h.get('curly'):
  for xx,yy in [(16,16),(17,12),(22,11),(28,12),(30,17)]:d.ellipse((xx-2,yy-2,xx+2,yy+2),fill=hair,outline=INK)
 if h.get('braid'):
  for yy in range(22,41,3):rect(d,(13+yy%2,yy,16+yy%2,yy+3),hair);line(d,[(14,yy),(16,yy)],trim)
 if h.get('beard'):
  poly(d,[(17,24),(22,26),(29,23),(30,30),(26,37),(21,36),(16,30)],hair);line(d,[(19,29),(22,34)],trim);line(d,[(26,28),(26,33)],trim)
 if direction!=3:
  rect(d,(20,20,21,21),'#2b493d');rect(d,(27,20,28,21),'#243b33');rect(d,(20,20,20,20),'#f3ead0');line(d,[(23,26),(26,26)],'#885d46')
 else:poly(d,[(16,17),(24,12),(31,17),(31,26),(27,30),(18,28)],hair)
 if h.get('goggle'):
  rect(d,(18,19,29,22),'#3c5853');rect(d,(19,19,22,21),'#84b1aa');rect(d,(26,19,29,21),'#b8d2c3')
 if cid=='A1':rect(d,(26,19,30,22),'#bb9d63');rect(d,(27,20,29,21),'#86bbae')
 if cid=='S3':d.arc((25,7,32,15),30,290,fill='#e5d49a',width=2)
 rect(d,(16,40,29,42),'#564c33');rect(d,(22,40,25,43),trim);rune(d,23,36,trim)
 # visible hands and equipment, some heroes hold shields rather than universal stick
 poly(d,[(12,32),(16,33),(16,40),(13,42),(10,39)],cloth);rect(d,(12,39,15,43),SKIN);rect(d,(31,34,35,38),SKIN)
 if direction==3:
  poly(d,[(17,30),(27,30),(32,46),(23,50),(14,46)],cloth);line(d,[(21,33),(24,45)],trim)
 weapon(d,h['weapon'],trim,frame%6 if state in ('attack','skill') else 0)
 if state=='skill':
  for k in range(4):
   xx=9+k*10; yy=45-((frame*5+k*7)%27);rect(d,(xx,yy,xx+1,yy+2),trim)
 if direction==1:body=body.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 if direction==2:
  # Side-facing face and body silhouette differ; equipment remains readable.
  ImageDraw.Draw(body).rectangle((26,20,28,22),fill=SKIN)
 if state=='hurt':body=ImageEnhance.Brightness(body).enhance(1.35)
 if state=='death':body=body.rotate(14+frame*12,resample=Image.Resampling.NEAREST,center=(24,55))
 im.alpha_composite(body,(0,bob+dy));return im.resize((96,128),Image.Resampling.NEAREST)
def enemy(eid,direction=0,frame=0,state='idle'):
 faction='Wf' if eid.startswith('Wf')else eid[0];n=int(eid[-1]);im=canvas();d=ImageDraw.Draw(im);shadow(d,20 if n==7 else 15)
 body=canvas();d=ImageDraw.Draw(body);bob=[0,-1,-1,0,1,0][frame%6]; dark='#19372f';pale='#b4c49b';green='#788b42';metal='#657a71';glow='#bee1b1'
 if faction=='L':
  if n==4:
   for x in (13,20,29,35):line(d,[(x,35),(x+3,43),(x-1,49)],'#70a797',2)
   d.ellipse((11,13,37,39),fill='#367f78',outline=INK);d.ellipse((15,16,31,29),fill='#84c5b1');d.ellipse((19,23,31,35),fill='#426b69');rect(d,(22,27,26,30),'#daf2c4')
  elif n==6:
   poly(d,[(23,10),(39,26),(38,45),(25,54),(9,43),(10,28)],'#566e83');poly(d,[(23,10),(25,33),(10,28)],'#9fc6c1');poly(d,[(25,33),(39,26),(38,45)],'#a1a3c0');poly(d,[(25,33),(25,54),(9,43)],'#447c7d');crystal(d,25,34,'#d2dab3')
  else:
   if n==2:pts=[(8,52),(7,45),(12,38),(19,35),(22,24),(20,17),(24,12),(33,14),(36,21),(30,27),(31,39),(38,43),(40,52)]
   elif n==5:pts=[(3,53),(4,41),(10,32),(17,35),(20,25),(28,25),(33,35),(42,34),(46,45),(44,54)]
   elif n==7:pts=[(2,52),(1,40),(8,30),(9,21),(20,17),(33,19),(40,28),(46,42),(46,53)]
   else:pts=[(7,51),(7,42),(12,32),(23,26),(33,30),(40,40),(41,51),(34,56),(16,56)]
   poly(d,pts,'#507a51' if n in(1,5)else'#3e8b79');poly(d,[(10,47),(14,35),(24,31),(31,35),(25,36),(18,42),(15,50)],'#88ad70' if n in(1,5)else'#78bda1',None)
   d.ellipse((19,40,29,49),fill='#bdd38d',outline='#304e44');rect(d,(22,42,25,46),'#ebedac');rect(d,(14,36,16,38),'#dbdeb1');rect(d,(30,37,32,39),'#d2dba6')
   if n==3:
    for x,y in [(10,38),(18,30),(29,30),(37,38)]:crystal(d,x,y,'#84b9af')
   if n==5:
    for x,y in [(10,42),(34,39),(29,27)]:d.ellipse((x-3,y-3,x+3,y+3),fill='#b2bd5d',outline='#52794c')
   if n==7:
    for x,h in [(12,8),(20,3),(28,5),(36,12)]:line(d,[(x,24),(x-2,h+5),(x+1,h)],'#947e4e',3);line(d,[(x-2,h+5),(x-7,h+3)],'#c5b87b');crystal(d,24,19,'#c3d996')
 elif faction=='Wf'and n in(1,3,4):
  if n==4:wing(d,20,27,col='#58686d',phase=frame%3);wing(d,29,27,True,col='#58686d',phase=frame%3)
  poly(d,[(10,37),(17,29),(30,31),(36,38),(41,40),(43,48),(37,47),(33,42),(31,54),(27,55),(26,44),(16,45),(13,55),(9,55),(11,44),(6,41)],'#3f5951')
  poly(d,[(11,34),(14,24),(19,22),(20,17),(24,22),(31,24),(32,31),(25,38),(17,38)],'#6f8372');poly(d,[(11,31),(7,33),(10,37),(20,38),(23,33)],'#8f9c83');rect(d,(15,28,17,29),'#dc9370');line(d,[(11,35),(16,36)],'#e8ddae')
  line(d,[(35,36),(42,31),(44,24)],'#6a7d65',4)
  if n==3:
   for x in (20,25,30):poly(d,[(x,32),(x+1,24),(x+5,30),(x+6,38)],'#93a795');poly(d,[(23,35),(35,36),(35,42),(26,42)],'#556d6a')
 else:
  ghost=faction=='P';demon=faction=='D';wolf=faction=='Wf';boss=n==7
  skin='#8b9b58' if faction=='G'else '#839585'if wolf else'#a6cbb8'if ghost else'#88916b';cloth='#5c5940' if faction=='G'else'#354b46'if wolf else'#597f78'if ghost else'#374947';trim='#ae9155'if faction=='G'else'#b2b894'if wolf else'#95cdbb'if ghost else'#c6a16c'
  heavy=n in(3,6,7)or(demon and n==5);w=4 if heavy else 0
  if n==4:
   wing(d,18,25,col='#687a50' if faction=='G'else'#3d635a',phase=frame%3);wing(d,30,25,True,col='#687a50' if faction=='G'else'#3d635a',phase=frame%3)
   if faction=='G':poly(d,[(3,17),(23,3),(44,18),(26,30)],'#648853');line(d,[(3,17),(44,18)],trim);line(d,[(23,3),(26,30)],trim)
  if ghost or n in(2,6):
   poly(d,[(17-w,28),(30+w,29),(36+w,53),(31,56),(26,52),(22,57),(16,53),(8-w,56),(12-w,39)],cloth)
   for x in(15,22,29):line(d,[(x,34),(x-1,49)],'#82a491'if ghost else'#566558')
  else:
   poly(d,[(14-w,29),(31+w,28),(36+w,43),(29+w,49),(16-w,48),(10-w,40)],cloth);rect(d,(14-w,44,20,55),'#48594a');rect(d,(26,44,33+w,55),'#3b4c42');rect(d,(12-w,53,21,57),'#695f43');rect(d,(26,53,35+w,57),'#766a4b')
  if heavy:
   poly(d,[(12-w,28),(23,31),(34+w,28),(35+w,43),(24,48),(11-w,41)],'#66786a'if not demon else'#455953');line(d,[(13-w,29),(24,34),(34+w,29)],trim,2);line(d,[(24,34),(24,44)],trim)
   for xx in (12-w,32+w):poly(d,[(xx-4,29),(xx,24),(xx+5,27),(xx+5,33),(xx-3,34)],'#819180'if not demon else'#637063')
  # asymmetric head and characteristic races
  if faction=='G':poly(d,[(16,20),(7,15),(10,25),(18,27)],skin);poly(d,[(29,21),(39,17),(35,26),(29,27)],skin)
  if wolf:poly(d,[(15,20),(14,10),(22,16)],skin);poly(d,[(27,16),(34,9),(33,25)],skin)
  poly(d,[(16,15),(24,12),(31,16),(33,24),(28,30),(19,29),(14,23)],skin);poly(d,[(17,16),(23,14),(28,17),(26,22),(18,21)],'#acb787'if faction=='G'else'#b2c4aa',None)
  if demon:
   for sx in(-1,1):poly(d,[(24+sx*7,18),(24+sx*13,9),(24+sx*11,4),(24+sx*6,13)],trim)
  if ghost:
   poly(d,[(13,24),(14,14),(23,9),(32,13),(36,26),(29,25),(25,18),(20,21),(17,27)],cloth);poly(d,[(18,21),(26,19),(30,23),(27,29),(20,28)],'#254940')
  rect(d,(18,21,21,22),'#cbe5ae'if ghost else'#dca47d');rect(d,(27,21,29,22),'#cbe5ae'if ghost else'#dca47d');line(d,[(20,27),(26,27)],'#4c604b')
  if n in(3,6)and not ghost:
   poly(d,[(14,21),(15,13),(24,10),(33,14),(34,23),(29,20),(24,18),(18,22)],'#718778'if not demon else'#54665d');line(d,[(16,14),(24,12),(32,16)],trim)
  if boss:
   for x,h in [(14,9),(20,3),(27,5),(33,11)]:poly(d,[(x-2,18),(x-3,h),(x,h-2),(x+2,17)],trim)
   rect(d,(14,16,33,18),trim);crystal(d,24,16,'#aad1a7'if not demon else'#d3aa70')
  if n==1:
   poly(d,[(35,31),(42,24),(44,26),(39,37),(35,41),(32,37)],'#acb9a1');line(d,[(32,38),(36,42)],trim,2)
  elif n==2:
   if faction=='G':
    d.ellipse((6,28,15,45),fill='#7f6d45',outline=INK);line(d,[(7,31),(14,31)],trim);line(d,[(35,36),(43,24),(38,20)],trim,2);d.ellipse((36,18,41,22),fill='#9b9e8b')
   elif wolf:weapon(d,'spear',trim)
   else:weapon(d,'lantern'if ghost else'thunder',trim)
  elif n==3:weapon(d,'stone'if ghost else'tower',trim)
  elif n==4:
   if ghost:
    poly(d,[(18,25),(9,21),(2,25),(10,31),(18,35)],'#94bb9e');poly(d,[(30,25),(39,20),(46,24),(39,32),(29,35)],'#89ad94');poly(d,[(21,35),(27,35),(30,48),(22,44),(17,49)],'#a5bd9b')
   else:weapon(d,'spear',trim)
  elif n==5:
   if faction=='G':
    poly(d,[(33,29),(43,27),(47,33),(44,47),(33,49),(30,43)],'#956c3c');line(d,[(33,31),(44,30)],trim,2);line(d,[(32,44),(44,43)],trim,2);line(d,[(42,28),(44,23),(40,20)],'#d6b46b');rect(d,(39,18,41,20),'#edbd77')
   elif wolf:weapon(d,'dual',trim);poly(d,[(14,18),(23,16),(23,26),(15,27)],'#d6cead');rect(d,(17,21,20,23),INK)
   elif ghost:weapon(d,'lantern',trim);line(d,[(10,27),(10,40)],trim,2);rect(d,(6,34,13,43),'#6da58f');rect(d,(8,36,11,41),'#c9edbd')
   else:weapon(d,'axe','#d29c58')
  elif n==6:
   if faction=='G':
    line(d,[(7,53),(7,7)],trim,2);poly(d,[(8,8),(23,10),(20,20),(10,22)],'#9b5e3e');rune(d,15,15,'#e4bd79');weapon(d,'dual',trim)
   elif wolf:
    weapon(d,'candle',trim)
    for sx in(-1,1):line(d,[(24+sx*8,16),(24+sx*10,8),(24+sx*7,3)],trim,2);line(d,[(24+sx*10,8),(24+sx*15,5)],trim,2)
   elif ghost:weapon(d,'axe',trim)
   else:
    weapon(d,'crystal',trim)
    for xx,yy in[(7,25),(37,37),(13,13)]:poly(d,[(xx,yy),(xx+6,yy-2),(xx+8,yy+7),(xx+2,yy+8)],'#c4c29c');line(d,[(xx+2,yy+2),(xx+5,yy+1)],'#687965')
  elif boss:
   weapon(d,'axe'if faction=='G'else'dual'if wolf or demon else'candle',trim)
   if faction=='G':crystal(d,10,30,'#91c3ae');crystal(d,35,29,'#8db3a7')
   if ghost:
    for xx,yy in[(5,16),(41,16),(5,36),(42,39)]:rect(d,(xx-2,yy,xx+2,yy+7),'#6c9985');rect(d,(xx-1,yy+1,xx+1,yy+5),'#d9edbd')
 if direction==1:body=body.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 if state=='attack':body=body.rotate([0,-3,-8,5,2,0][frame%6],resample=Image.Resampling.NEAREST,center=(24,55))
 if state=='death':body=body.rotate(10+frame*12,resample=Image.Resampling.NEAREST,center=(24,55));body.putalpha(body.getchannel('A').point(lambda a:int(a*(1-frame/7))))
 if state=='hurt':body=ImageEnhance.Brightness(body).enhance(1.4)
 im.alpha_composite(body,(0,bob));return im.resize((96,128),Image.Resampling.NEAREST)
PALETTES={
'forest':['#142f28','#274b35','#416744','#698753','#b6c183','#56604a'],
'cave':['#172c29','#30443b','#4a5d4a','#758065','#c4b57c','#50594e'],
'marsh':['#132c2b','#25483d','#3c6855','#69916d','#a9c4a2','#3e6961'],
'grave':['#192d2c','#324741','#4f665b','#799184','#bbc9ac','#5c726b'],
'rift':['#1f2c26','#3a4634','#5b6244','#85805b','#d0a772','#585545']}
def decor(kind,theme='forest',seed=1):
 r=random.Random(seed);p=PALETTES[theme];im=canvas((96,128));d=ImageDraw.Draw(im)
 d.ellipse((8,102,88,119),fill='#081c1990')
 if kind=='tree':
  poly(d,[(37,55),(55,53),(60,95),(76,110),(57,107),(50,101),(39,111),(19,111),(36,98)],'#36473b');poly(d,[(40,59),(46,58),(46,99),(35,107),(30,107),(40,93)],'#66705a',None)
  for j in range(10):
   x=r.randrange(37,56);y=r.randrange(62,103);line(d,[(x,y),(x-2,y+8)],'#1e332c')
  for cx,cy,rx,ry in[(45,31,33,23),(26,49,24,21),(68,47,25,24),(48,61,29,21),(51,20,21,17)]:
   poly(d,[(cx-rx,cy),(cx-rx+7,cy-ry+6),(cx-10,cy-ry),(cx+12,cy-ry+3),(cx+rx,cy-7),(cx+rx-4,cy+12),(cx+6,cy+ry),(cx-rx+6,cy+ry-5)],p[1])
   for z in range(65):
    xx=r.randrange(cx-rx+5,cx+rx-4); yy=r.randrange(cy-ry+4,cy+ry-3)
    if ((xx-cx)/rx)**2+((yy-cy)/ry)**2<.8:
     col=p[2] if z%3 else p[3];rect(d,(xx,yy,xx+r.randrange(2,7),yy+r.randrange(1,4)),col)
  for i in range(20):
   xx=r.randrange(15,80);yy=r.randrange(30,70);rect(d,(xx,yy,xx+2,yy+1),p[4] if i%5==0 else p[3])
 elif kind=='rock':
  poly(d,[(17,94),(20,73),(36,59),(61,61),(76,75),(82,97),(65,109),(34,111)],p[2]);poly(d,[(20,74),(37,60),(60,62),(63,78),(48,87),(23,88)],p[3]);poly(d,[(49,87),(63,78),(76,76),(80,96),(65,105),(47,106)],p[1]);line(d,[(37,63),(34,72),(43,81)],p[4]);line(d,[(63,79),(58,93),(66,101)],p[0]);
  for i in range(40):
   x=r.randrange(24,69);y=r.randrange(93,110);rect(d,(x,y,x+3,y+1),'#58754f'if theme!='rift'else'#8d7b4a')
 elif kind=='crystal':
  poly(d,[(17,103),(31,89),(66,87),(80,104),(58,113),(28,113)],p[1]);crystal(d,46,62,'#b8a775'if theme=='cave'else'#70ad99',5);crystal(d,24,88,'#aa9263'if theme=='cave'else'#87c1aa',3);crystal(d,72,89,'#d2ba7b'if theme=='cave'else'#7fae98',2)
 elif kind=='grave':
  poly(d,[(25,107),(26,53),(37,43),(59,43),(69,55),(67,106)],'#61786a');poly(d,[(26,54),(38,46),(58,46),(65,55),(63,99),(30,101)],'#91a08a');line(d,[(48,48),(46,69),(54,76),(48,87)],'#415e53',2);rune(d,45,68,'#c8d5ae');rect(d,(20,103,74,111),'#435f50');rect(d,(22,103,72,105),'#91a580')
 elif kind=='lantern':
  poly(d,[(36,113),(39,102),(48,100),(58,106),(62,114)],'#546958');rect(d,(45,49,49,107),'#6b765a');line(d,[(46,50),(46,26),(67,26),(69,38)],'#b4ae79',3);poly(d,[(61,36),(76,36),(79,61),(59,61)],'#4b705d');rect(d,(64,39,73,56),'#bad89c');rect(d,(66,42,70,53),'#f3eab5');line(d,[(61,36),(76,36)],'#d2c98e',2)
 elif kind=='roots':
  for j in range(7):
   x=28+j*7;line(d,[(48,49),(x,77),(x+r.randrange(-20,20),102),(x-4,112)],p[2],6);line(d,[(48,49),(x,77),(x+r.randrange(-10,10),102)],p[3],2)
 elif kind=='fern':
  for j in range(7):
   x=12+j*11;y=70+abs(j-3)*8;line(d,[(48,113),(x,y)],p[3],2)
   for k in range(5):
    xx=48+(x-48)*(k+1)/6; yy=113+(y-113)*(k+1)/6
    poly(d,[(xx,yy),(xx-8,yy-7),(xx-3,yy+1)],p[2],None);poly(d,[(xx,yy),(xx+7,yy-8),(xx+3,yy+1)],p[3],None)
 elif kind=='core':
  poly(d,[(17,101),(31,91),(67,91),(82,103),(67,116),(30,116)],'#365c49');poly(d,[(21,99),(33,88),(64,88),(77,99),(64,108),(33,108)],'#8b9d73');crystal(d,49,66,'#a9d7b2',5)
  for x in(26,73):line(d,[(x,97),(x,65),(x+(-5 if x<40 else 5),56)],'#a49d68',3)
 return im

def terrain(theme,kind='ground',seed=1):
 p=PALETTES[theme];r=random.Random(seed);im=Image.new('RGBA',(48,48));d=ImageDraw.Draw(im)
 if kind=='high':
  rect(d,(0,12,47,47),p[0]);rect(d,(0,0,47,35),p[2]);rect(d,(1,1,46,33),p[3]);line(d,[(0,34),(47,34)],p[4]);line(d,[(4,37),(4,46)],p[1]);line(d,[(24,37),(24,47)],p[1]);line(d,[(36,36),(36,45)],p[2])
 else:
  rect(d,(0,12,47,47),p[1]if kind=='ground'else p[5])
  for i in range(65):
   x=r.randrange(48);y=r.randrange(12,48);col=p[r.choice([1,2,2,3])]if kind=='ground'else p[r.choice([2,3,5,5])];rect(d,(x,y,x+r.randrange(1,5),y+r.randrange(0,2)),col)
  if kind=='road':
   for xx,yy in[(2,15),(25,15),(13,29),(37,29),(2,41),(25,41)]:
    line(d,[(xx,yy),(xx+17,yy),(xx+20,yy+9)],p[1]);line(d,[(xx+1,yy+1),(xx+15,yy+1)],p[3])
 return im

def landscape(theme):
 r=random.Random(144);p=PALETTES[theme];im=Image.new('RGBA',(480,240),p[0]);d=ImageDraw.Draw(im)
 for y in range(240):
  k=min(3,y//65);rect(d,(0,y,479,y),p[min(k,2)])
 # distant forest columns and fog bands
 for layer in range(3):
  for i in range(20):
   x=r.randrange(-20,500);w=r.randrange(5,18)+layer*3;h=r.randrange(80,190);col=p[max(0,2-layer)]
   poly(d,[(x,0),(x+w,0),(x+w-3,h),(x+w+10,210),(x-10,210),(x+4,h)],col,None);line(d,[(x+4,75),(x-18,49),(x-32,46)],col,4+layer)
 # winding luminous stream
 poly(d,[(275,118),(309,118),(281,146),(321,163),(269,186),(301,206),(227,240),(137,240),(220,203),(209,186),(274,162),(251,145)],'#365c51'if theme!='rift'else'#7b6946',None)
 for j in range(70):
  x=r.randrange(188,303);y=r.randrange(128,237);w=r.randrange(2,15)
  if im.getpixel((x,y))[:3]in[(54,92,81),(123,105,70)]:rect(d,(x,y,x+w,y),p[3]if j%3 else p[4])
 for i,x in enumerate((-150,-55,300,410)):
  y=-74+r.randrange(-10,10);tree=decor('tree',theme,i).resize((240,320),Image.Resampling.NEAREST);im.alpha_composite(tree,(x,y))
 for x,y,s in[(-30,90,1.5),(368,105,1.4),(52,159,.65),(308,153,.8),(20,191,.8),(408,183,.7)]:
  ob=decor('rock'if theme in('cave','rift')else'fern',theme,int(x+100));ob=ob.resize((int(96*s),int(128*s)),Image.Resampling.NEAREST);im.alpha_composite(ob,(int(x),int(y)))
 if theme=='cave':im.alpha_composite(decor('crystal',theme), (330,108));im.alpha_composite(decor('crystal',theme).resize((65,87),Image.Resampling.NEAREST),(84,118))
 if theme=='grave':im.alpha_composite(decor('grave',theme),(335,109));im.alpha_composite(decor('lantern',theme),(111,93))
 if theme=='rift':im.alpha_composite(decor('roots',theme),(303,110));d=ImageDraw.Draw(im);d.arc((285,45,365,170),185,355,fill='#af9b60',width=3)
 d=ImageDraw.Draw(im)
 for i in range(45):
  x=r.randrange(38,450);y=r.randrange(90,230);rect(d,(x,y,x+1,y+1),'#c5d6a0'if i%3 else'#7db19c')
 return im.resize((960,480),Image.Resampling.NEAREST)
def portrait(sprite,cid,theme='forest'):
 im=Image.new('RGBA',(192,240),'#17392e');d=ImageDraw.Draw(im)
 poly(d,[(0,0),(192,0),(192,240),(118,240)],'#214334',None);line(d,[(7,7),(184,7),(184,232),(7,232),(7,7)],'#687e53',2)
 for k in range(8):line(d,[(15+k*24,15),(15+k*24,225)],'#294b3a')
 for xx,yy in[(17,17),(175,17),(17,222),(175,222)]:rune(d,xx,yy,'#6f8054')
 crop=sprite.crop((8,10,88,106));crop=crop.resize((200,240),Image.Resampling.NEAREST);im.alpha_composite(crop,(-4,0));return im

def export_unit(cid,is_enemy=False):
 fn=enemy if is_enemy else hero;prefix='enemy'if is_enemy else'hero';folder=f'enemies/{cid}'if is_enemy else f'characters/{cid}'
 base=fn(cid);save(base,f'{prefix}_{cid}.png',pivot=[48,116]);save(base,f'{folder}/idle.png',pivot=[48,116]);save(portrait(base,cid),f'{folder}/portrait.png');save(portrait(base,cid),f'portraits/{prefix}_{cid}.png')
 states=['idle','walk','attack','hurt','death']if is_enemy else['idle','attack','skill','hurt','death']
 for state in states:
  count=6 if state not in('hurt',)else 3;sheet=Image.new('RGBA',(96*count,128*4));frames=[]
  for direction in range(4):
   for f in range(count):
    fr=fn(cid,direction,f,state);sheet.alpha_composite(fr,(f*96,direction*128));frames.append(dict(direction=['south','west','east','north'][direction],index=f,rect=[f*96,direction*128,96,128]))
  save(sheet,f'{folder}/{state}_sheet.png',frame_size=[96,128],columns=count,rows=4,pivot=[48,116],fps=8 if state!='idle'else 5)
  (OUT/folder/f'{state}_sheet.json').write_text(json.dumps(dict(frame_size=[96,128],pivot=[48,116],fps=8 if state!='idle'else 5,frames=frames),indent=2))

if __name__=='__main__':
 for h in DATA['roster']:
  export_unit(h['id']);print('Hero',h['id'],flush=True)
 for e in DATA['enemies']:
  export_unit(e['id'],True);print('Enemy',e['id'],flush=True)
 for theme in PALETTES:
  for kind in('ground','road','high'):
   for v in range(3):save(terrain(theme,kind,v+1),f'maps/{theme}/{kind}_{v}.png',tile_size=[48,36],image_offset=[0,-12])
  for kind in('tree','rock','crystal','grave','lantern','roots','fern','core'):save(decor(kind,theme),f'maps/{theme}/{kind}.png',pivot=[48,112])
  save(landscape(theme),f'maps/{theme}/chapter.png');print('Map',theme,flush=True)
 # icon uses original roster art, independently of legacy puzzle branding
 icon=Image.new('RGBA',(256,256),'#18392d');d=ImageDraw.Draw(icon);poly(d,[(24,37),(128,10),(232,37),(239,209),(128,246),(17,209)],'#395a3d');line(d,[(24,37),(128,10),(232,37),(239,209),(128,246),(17,209),(24,37)],'#b3b681',5)
 icon.alpha_composite(hero('A1').resize((192,256),Image.Resampling.NEAREST),(32,-10));save(icon.resize((1024,1024),Image.Resampling.NEAREST),'app-icon.png')
 contact=Image.new('RGBA',(768,4*160),'#142f28');d=ImageDraw.Draw(contact)
 for i,h in enumerate(DATA['roster']):
  x=(i%8)*96;y=(i//8)*160;contact.alpha_composite(hero(h['id']),(x,y));d.text((x+40,y+135),h['id'],fill='#dce9c6')
 save(contact,'hero-contact-sheet.png')
 contact=Image.new('RGBA',(768,5*160),'#142f28');d=ImageDraw.Draw(contact)
 for i,h in enumerate(DATA['enemies']):
  x=(i%8)*96;y=(i//8)*160;contact.alpha_composite(enemy(h['id']),(x,y));d.text((x+40,y+135),h['id'],fill='#dce9c6')
 save(contact,'enemy-contact-sheet.png')
 (ROOT/'asset_docs/art_manifest.json').write_text(json.dumps(dict(version=1,source='Original procedural pixel painting, Python/Pillow',assets=manifest),ensure_ascii=False,indent=2))
 print('Exported',len(manifest),'PNG assets',flush=True)
