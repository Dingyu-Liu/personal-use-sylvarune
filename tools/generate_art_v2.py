#!/usr/bin/env python3
"""SylvaRune v2: separately posed pixel figures and independently composed portraits.
No image-generation API or copied imagery. Coordinates are authored, not filtered images.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageColor
import math, json, hashlib, random, re, argparse
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'assets/hd'; SRC=ROOT/'art_source/v2'; SRC.mkdir(parents=True,exist_ok=True)
DATA=json.loads((ROOT/'data/design.json').read_text()); INK='#172629'
def rgb(c):return ImageColor.getrgb(c)[:3] if isinstance(c,str)else c[:3]
def shade(c,k):return tuple(max(0,min(255,round(v*k)))for v in rgb(c))
def mix(a,b,t):return tuple(round(x*(1-t)+y*t)for x,y in zip(rgb(a),rgb(b)))
# Explicit authoritative identity, anatomy and signed anatomical handedness.
# own left is +x in south view; left/right are never swapped by a bitmap mirror.
BASE={
'A1':dict(g='m',age=24,height=178,body='lean',race='wing',skin='#CAA67D',hair='#7F9585',coat='#24483B',trim='#A37B50',glow='#A4D8BE',weapon='bow',hand='L',hairdo='short',wings='#76503B',eye='#607F6E'),
'A2':dict(g='f',age=31,height=182,body='tall',race='elf',skin='#B49B76',hair='#80513C',coat='#263F32',trim='#8E4637',glow='#D3974D',weapon='bow',hand='L',hairdo='braidL',eye='#A77E44'),
'A3':dict(g='m',age=38,height=184,body='broad',race='human',skin='#C5B19A',hair='#454C49',coat='#27453E',trim='#C3CCC8',glow='#A9DEDF',weapon='crossbow',hand='R',hairdo='short',eye='#8BA9AC'),
'F1':dict(g='f',age=23,height=164,body='round',race='human',skin='#E0B58F',hair='#8C4638',coat='#536B45',trim='#AE8050',glow='#F0B967',weapon='lantern',hand='L',hairdo='curl',eye='#895D44'),
'F2':dict(g='f',age=30,height=176,body='tall',race='elf',skin='#BAA38F',hair='#B1C9D2',coat='#244C46',trim='#779C9E',glow='#B7E5E2',weapon='rainstaff',hand='R',hairdo='braidR',eye='#779DAA'),
'F3':dict(g='m',age=45,height=137,body='dwarf',race='dwarf',skin='#B78661',hair='#303532',coat='#2A463A',trim='#A76D43',glow='#A9D8CF',weapon='thunder',hand='R',hairdo='short',beard='triple',eye='#6A5140'),
'D1':dict(g='m',age=60,height=142,body='dwarf',race='dwarf',skin='#B87F61',hair='#81583E',coat='#243B31',trim='#68806A',glow='#B0BF7E',weapon='tower',hand='L',hairdo='short',beard='fan',eye='#9E825E'),
'D2':dict(g='f',age=42,height=179,body='broad',race='human',skin='#BA997F',hair='#D5D9CC',coat='#1F4035',trim='#D8DDD0',glow='#E3D9A5',weapon='shield',hand='L',hairdo='pony',eye='#708D7C'),
'D3':dict(g='m',age=68,height=232,body='giant',race='wolf',skin='#8B9390',hair='#59645F',coat='#2D4437',trim='#626D68',glow='#C7A16A',weapon='stone',hand='L',hairdo='fur',eye='#C7A16A'),
'W1':dict(g='m',age=28,height=190,body='lean',race='wolf',skin='#7D7565',hair='#615E54',coat='#345B42',trim='#C2BEA8',glow='#72B8A0',weapon='dual',hand='both',hairdo='fur',eye='#9ABCB3'),
'W2':dict(g='f',age=38,height=140,body='dwarf',race='dwarf',skin='#C18B62',hair='#984F38',coat='#344C39',trim='#65432F',glow='#D88B45',weapon='axe',hand='both',hairdo='doublebraid',eye='#BC9459'),
'W3':dict(g='f',age=29,height=181,body='athlete',race='wing',skin='#B38C69',hair='#4F4338',coat='#24483B',trim='#B6A16F',glow='#91B9C5',weapon='spear',hand='both',hairdo='bob',wings='#D9D6C8',eye='#A49C75'),
'H1':dict(g='f',age=27,height=174,body='soft',race='elf',skin='#DDC09B',hair='#B08B55',coat='#657A51',trim='#DADBC8',glow='#B6D893',weapon='leafstaff',hand='R',hairdo='long',eye='#97AB71'),
'H2':dict(g='f',age=31,height=165,body='small',race='fox',skin='#D4AC88',hair='#684333',coat='#516B4B',trim='#6B7050',glow='#A9D5C4',weapon='medicine',hand='L',hairdo='bob',fur='#B88347',eye='#A88A54'),
'H3':dict(g='m',age=51,height=188,body='thin',race='human',skin='#C1AA8F',hair='#A79B78',coat='#263F36',trim='#707872',glow='#D9BF83',weapon='candle',hand='both',hairdo='curl',beard='stubble',eye='#665D45'),
'S1':dict(g='m',age=26,height=174,body='thin',race='fox',skin='#C4A484',hair='#294C4A',coat='#8B9E75',trim='#315E5B',glow='#B9D9B4',weapon='chime',hand='R',hairdo='bob',fur='#315E5B',eye='#A8C6BC'),
'S2':dict(g='m',age=37,height=188,body='thin',race='elf',skin='#B4AE90',hair='#294336',coat='#455C3E',trim='#75664D',glow='#A9C58D',weapon='disc',hand='R',hairdo='short',eye='#665D45'),
'S3':dict(g='f',age=34,height=170,body='tall',race='human',skin='#A78264',hair='#293A45',coat='#243E38',trim='#315E65',glow='#C8B77C',weapon='compass',hand='L',hairdo='longbob',eye='#687F8C')}
COLS={'idle':6,'walk':8,'attack':16,'skill':12,'hurt':4,'death':6}
class Painter:
 def __init__(self,size,scale=1):self.im=Image.new('RGBA',size);self.d=ImageDraw.Draw(self.im);self.s=scale
 def pts(self,p):return[(round(x*self.s),round(y*self.s))for x,y in p]
 def poly(self,p,c,outline=INK,w=1):
  q=self.pts(p);self.d.polygon(q,fill=c)
  if outline:self.d.line(q+[q[0]],fill=outline,width=max(1,round(w*self.s)),joint='curve')
 def line(self,p,c,w=1):self.d.line(self.pts(p),fill=c,width=max(1,round(w*self.s)),joint='curve')
 def ellipse(self,b,c,o=None,w=1):self.d.ellipse(tuple(round(v*self.s)for v in b),fill=c,outline=o,width=max(1,round(w*self.s)))
 def rect(self,b,c):self.d.rectangle(tuple(round(v*self.s)for v in b),fill=c)
 def limb(self,a,b,width,c,metal=False):
  dx,dy=b[0]-a[0],b[1]-a[1];ll=max(.1,math.hypot(dx,dy));nx=-dy/ll*width/2;ny=dx/ll*width/2
  self.poly([(a[0]+nx,a[1]+ny),(b[0]+nx*.78,b[1]+ny*.78),(b[0]-nx*.78,b[1]-ny*.78),(a[0]-nx,a[1]-ny)],c)
  self.line([(a[0]-nx*.6,a[1]-ny*.6),(b[0]-nx*.5,b[1]-ny*.5)],shade(c,1.28),2 if metal else 1)
  if metal:self.line([(a[0]+nx*.5,a[1]+ny*.5),(b[0]+nx*.5,b[1]+ny*.5)],shade(c,.7))
 def hand(self,xy,c):
  x,y=xy;self.poly([(x-2,y-3),(x+2,y-3),(x+3,y+1),(x+1,y+4),(x-2,y+3),(x-3,y)],c);self.line([(x-1,y),(x-1,y+3)],shade(c,.72))
 def rune(self,x,y,c,sz=1):self.line([(x,y-4*sz),(x,y+4*sz)],c);self.line([(x-3*sz,y-2*sz),(x,y+1*sz),(x+3*sz,y-2*sz)],c)
 def badge(self,x,y):
  self.d.arc(tuple(round(v*self.s)for v in(x-2,y-2,x+2,y+3)),45,320,fill='#BDBA8A',width=max(1,round(self.s)));self.poly([(x,y-2),(x+1,y),(x,y+2),(x-1,y)],'#BDBA8A',None)
def pose(state,f,n,kind):
 t=f/n; wave=math.sin(t*math.tau);impact=max(0,math.sin((t-.22)*math.pi/.48))if .22<t<.70 else 0
 recoil=max(0,math.sin((t-.65)*math.pi/.35))if t>.65 else 0
 return dict(t=t,breathe=math.sin(t*math.tau),stride=wave*9 if state=='walk'else 0,crouch=(2+math.cos(t*math.tau*2))if state=='walk'else 3*impact if state in('attack','skill')else 0,lean=(-3*math.sin(t*math.pi*2)+5*impact)if state=='attack'else 0,cast=math.sin(math.pi*t)if state=='skill'else 0,impact=impact if state=='attack'else 0,draw=(min(1,t/.36) if t<.56 else max(0,1-(t-.56)/.10))if state=='attack'else 0,death=t if state=='death'else 0,hurt=math.sin(t*math.pi)*4 if state=='hurt'else 0)
def face(p,x,y,sz,h,direction,blink=False,expr='neutral'):
 # Anime plane construction: structured hair clusters, narrow chin, legible iris/highlight.
 u=sz/24; hair=h['hair'];skin=h['skin'];dark=shade(hair,.55);hi=mix(hair,'#DAE6CB',.32); female=h.get('g')=='f';wolf=h['race']=='wolf';fox=h['race']=='fox';side=direction in(1,2);sgn=-1 if direction==1 else 1
 def P(pts,c,o=INK):p.poly([(x+a*u,y+b*u)for a,b in pts],c,o)
 def L(pts,c,w=1):p.line([(x+a*u,y+b*u)for a,b in pts],c,w*u)
 def R(b,c):p.rect((x+b[0]*u,y+b[1]*u,x+b[2]*u,y+b[3]*u),c)
 # Hair mass and anatomical ears remain in signed body positions.
 if h['hairdo']in('bob','longbob','curl','long','braidL','braidR'):
  length=32 if h['hairdo']=='long'else 26 if h['hairdo']=='longbob'else 22
  P([(-12,-4),(-9,-9),(1,-11),(10,-6),(13,7),(12,length-15),(7,length-9),(-8,length-10),(-14,length-16)],dark)
 if wolf or fox:
  fur=h.get('fur',skin)
  P([(-10,-4),(-12,-16),(-6,-13),(-2,-6)],fur);P([(4,-6),(10,-16),(13,-14),(12,-2)],fur)
  P([(-9,-7),(-10,-12),(-5,-7)],'#D1B6A2'if fox else'#C1C2AE',None);P([(7,-6),(10,-12),(11,-6)],'#D1B6A2'if fox else'#C1C2AE',None)
 if h['race']=='elf':
  P([(-9,1),(-18,-3),(-15,5),(-9,8)],skin);P([(9,0),(18,-5),(15,5),(9,8)],shade(skin,.88));L([(-15,0),(-11,5)],shade(skin,.68))
 # facial shape adult jaw vs animal muzzle
 P([(-10,-3),(-5,-7),(5,-7),(10,-2),(10,9),(6,15),(0,18),(-6,15),(-10,9)],skin)
 P([(-9,-2),(-5,-5),(3,-5),(5,0),(4,10),(0,14),(-6,12),(-9,6)],mix(skin,'#FFEDD0',.3),None)
 P([(5,-4),(10,-1),(10,9),(5,15),(1,17),(2,12),(7,8)],shade(skin,.82),None)
 if direction==3:
  P([(-12,-3),(-7,-9),(2,-10),(10,-6),(13,1),(11,13),(6,18),(-7,17),(-12,9)],hair)
  for a in range(-8,10,4):L([(a,-4),(a-1,8),(a+2,14)],hi)
 else:
  # Eyes contain sclera, colored iris, pupil and a single highlight, not dot faces.
  for ex in([-4,5]if not side else[sgn*5]):
   ew=4 if female else 4;yy=5 if expr!='alert'else 4
   if blink:L([(ex-2,yy+1),(ex+2,yy+1)],'#403D35')
   else:
    P([(ex-3,yy-1),(ex+2,yy-1),(ex+3,yy+1),(ex+1,yy+4),(ex-2,yy+3)],'#ECE3CE',None)
    R((ex-1,yy,ex+1,yy+3),h['eye']);R((ex,yy,ex+1,yy+2),'#24312E');R((ex-1,yy,ex-1,yy),'#FFF7DD')
    L([(ex-3,yy),(ex-2,yy-1),(ex+2,yy-1)],dark,1.2 if female else 1)
   L([(ex-3,1),(ex+2,1 if expr=='happy'else 0)],shade(hair,.65))
  if not wolf:
   L([(1,8),(0,10),(2,10)],shade(skin,.72));L([(-1,14),(2,14),(3,13 if expr=='happy'else 14)],'#8F6C5B')
   if female:R((-7,11,-5,11),mix(skin,'#D78B78',.4))
   if h['age']>=38:L([(-7,10),(-6,11)],shade(skin,.74));L([(5,11),(6,10)],shade(skin,.74))
  else:
   P([(-3,9),(6,7),(13,11),(11,16),(5,18),(-3,15)],mix(skin,'#DFDCC7',.46));P([(10,10),(14,10),(14,13),(11,14)],'#253331');L([(1,16),(9,16)],'#48564C')
 if direction!=3 and expr in('hurt','focus'):
  if expr=='hurt':
   L([(-8,1),(-3,-1)],shade(hair,.6));L([(3,-1),(8,1)],shade(hair,.6));L([(-2,15),(0,14),(3,15)],'#805F51')
  else:
   L([(-8,-1),(-3,2)],shade(hair,.6),1.3);L([(3,2),(8,-1)],shade(hair,.6),1.3);L([(-6,5),(-2,5)],shade(hair,.6));L([(3,5),(7,5)],shade(hair,.6));L([(-2,14),(3,14)],'#805F51')
 # Stranded asymmetric bangs; canopy divided into authored locks, not uniform cap.
 P([(-12,-3),(-10,-8),(-5,-11),(2,-12),(9,-9),(12,-3),(10,4),(7,0),(6,-5),(2,1),(0,-3),(-4,4),(-6,-1),(-10,8),(-12,3)],hair)
 P([(-10,-6),(-5,-9),(0,-9),(-3,-6),(-6,-1),(-7,-5)],hi,None)
 P([(1,-10),(7,-8),(9,-4),(6,-6),(4,-6),(2,-1)],mix(hair,'#d4e1cb',.22),None)
 L([(-10,0),(-9,6)],hi);L([(8,-6),(10,-2),(10,2)],shade(hair,.75))
 if h['hairdo']=='curl':
  for xx,yy in[(-12,2),(-12,9),(-10,17),(11,4),(12,12),(9,18)]:
   p.ellipse((x+(xx-3)*u,y+(yy-3)*u,x+(xx+3)*u,y+(yy+3)*u),hair,dark);L([(xx-2,yy-1),(xx,yy-2),(xx+2,yy)],hi)
 if h['hairdo']in('braidL','braidR','doublebraid'):
  sides=[1]if h['hairdo']=='braidL'else[-1]if h['hairdo']=='braidR'else[-1,1]
  for sign in sides:
   # sign follows own side in south; north reverses projection, not asset.
   sign*=(-1 if direction==3 else 1)
   for j in range(h.get('braid_count',7)):
    xx=sign*(10+(j%2));yy=12+j*4;P([(xx-2,yy),(xx,yy-2),(xx+3,yy),(xx+1,yy+5),(xx-2,yy+3)],hair);L([(xx-1,yy),(xx+1,yy+2)],hi)
   yy=12+(h.get('braid_count',7)-1)*4;R((sign*11-2,yy+2,sign*11+2,yy+4),h['trim'])
 if h.get('beard')in('fan','triple')and direction!=3:
  P([(-9,11),(-3,14),(3,14),(9,11),(10,19),(6,28),(0,29),(-7,26),(-11,18)],hair)
  for xx in(-6,-2,3,7):L([(xx,16),(xx-1,22),(xx,26)],hi)
  if h['beard']=='triple':
   for xx,yy in[(-6,24),(0,27),(6,24)]:R((xx-2,yy,xx+2,yy+2),'#A76D43')
  else:
   for xx in(-4,4):R((xx-1,27,xx+1,30),'#7C946D')
 if h.get('beard')=='stubble'and direction!=3:
  for xx in range(-6,8,2):R((xx,15+abs(xx)//3,xx,16+abs(xx)//3),shade(hair,.7))
 cid=h.get('id')
 if cid=='A1'and direction!=3:
  # right eye = viewer-left in front, strap stays on actual anatomical side.
  ex=-4 if not side else(-4 if direction==1 else 2);p.ellipse((x+(ex-4)*u,y+2*u,x+(ex+4)*u,y+10*u),None,h['trim']);L([(ex-4,5),(-12,4)],h['trim'])
 if cid in('A3','F3'):
  R((-10,-5,10,-1),shade(h['coat'],.6));R((-8,-5,-2,-1),'#6F929F'if cid=='F3'else'#54786C');R((2,-5,8,-1),'#6F929F'if cid=='F3'else'#54786C');L([(-8,-5),(-3,-5)],'#B4CEBE')
 if cid=='S3':
  ex=11 if direction!=3 else-11;p.d.arc(tuple(round(v*p.s)for v in(x+(ex-3)*u,y-4*u,x+(ex+3)*u,y+4*u)),70,310,fill='#AAB6B0',width=max(1,round(2*u*p.s)))
 if cid=='F1':
  L([(-10,1),(-7,0)],h['trim']);L([(-10,3),(-7,2)],h['trim'])
 if cid=='S2'and direction!=3:
  L([(8,8),(6,10),(8,13),(5,14)],'#75664D');L([(7,11),(9,11)],'#75664D')
def equipment(p,kind,hand,h,u=1,angle=0,energy=0):
 x,y=hand;co=math.cos(angle);si=math.sin(angle);trim=h['trim'];glow=h['glow'];metal='#98AAA6';dark='#354B4A'
 def T(a,b):return(x+(a*co-b*si)*u,y+(a*si+b*co)*u)
 def P(ps,c,o=INK):p.poly([T(a,b)for a,b in ps],c,o)
 def L(ps,c,w=1):p.line([T(a,b)for a,b in ps],c,w*u)
 def crystal(cx,cy,col):
  P([(cx,cy-8),(cx+4,cy-3),(cx+3,cy+4),(cx,cy+8),(cx-4,cy+1),(cx-3,cy-4)],col);P([(cx,cy-7),(cx,cy+6),(cx-3,cy)],mix(col,'#f0f4d6',.45),None);L([(cx+1,cy),(cx+3,cy-3)],'#ecf2da')
 if kind=='sling':
  L([(0,0),(10,-23),(17,-17),(7,-3),(0,0)],'#B4A478',2);P([(9,-24),(14,-26),(18,-22),(16,-17),(11,-18)],'#899787');L([(0,0),(-3,13)],'#776347',2);return
 if kind=='bomb':
  P([(-9,-17),(7,-19),(13,-13),(12,11),(3,16),(-10,12)],'#97683F');L([(-9,-12),(12,-14)],'#C6A575',3);L([(-9,8),(12,7)],'#C6A575',3);L([(5,-18),(9,-26),(6,-30)],'#CBB77E',2);P([(5,-36),(9,-31),(7,-27),(3,-30)],'#E6B46E');return
 if kind=='scythe':
  L([(0,33),(0,-39)],'#6C806C',3);sweep=1 if x<48 else -1;P([(sweep*a,b)for a,b in[(0,-34),(8,-44),(24,-46),(36,-38),(43,-23),(30,-33),(20,-36),(9,-33),(0,-24)]],'#9EB9A7');L([(sweep*a,b)for a,b in[(41,-25),(30,-37),(23,-42)]],'#D4E0C0',2);return
 if kind=='pick':
  L([(0,30),(0,-32)],'#8A6C43',4);P([(-1,-34),(-9,-40),(-17,-36),(-21,-26),(-15,-31),(-8,-31),(0,-27),(10,-30),(21,-23),(18,-34),(8,-39)],'#83998B');L([(-19,-30),(-16,-35),(-10,-37)],'#D1DBBD',2);return
 if kind=='bow':
  L([(0,-31),(7,-26),(12,-15),(14,-1),(12,13),(6,25),(0,30)],'#24372E',4);L([(0,-31),(7,-26),(12,-15),(13,-1),(11,13),(6,25),(0,30)],'#9C8061',2);L([(0,-31),(-5-energy*11,0),(0,30)],'#D7C8A0');L([(-8-energy*8,0),(26,0)],'#C2AE7F');P([(25,-2),(29,0),(25,2),(23,0)],metal);L([(12,-7),(12,4)],trim,3);L([(9,-20),(11,-18)],trim,2);L([(8,19),(6,22)],trim,2)
  if h['id']=='A2':crystal(24,0,glow)
 elif kind=='crossbow':
  P([(-19,-3),(16,-3),(20,0),(15,4),(-16,4),(-19,10),(-22,10)],'#577577');L([(5,-14),(12,-10),(15,0),(12,10),(5,15)],metal,3);L([(5,-14),(5,15)],'#ddd8b9');L([(-16,-1),(24,-1)],'#c1d6cf');
  for xx in(-9,-3,3):P([(xx,-5),(xx+3,-5),(xx+3,-2),(xx,-2)],glow)
 elif kind in('tower','shield','stone'):
  w=16 if kind=='stone'else 14;col='#3F4647'if kind=='stone'else'#68806A'if kind=='tower'else'#1F4035'
  ps=[(-w,-26),(w-5,-26),(w,-20),(w,23),(0,31),(-w,25)]
  if kind=='stone':ps=[(-w,-27),(w-6,-27),(w-6,-19),(w,-19),(w,25),(0,32),(-w,25)]
  P(ps,col);L(ps+[ps[0]],trim,2);P([(-w+3,-22),(-5,-23),(-5,25),(-w+3,22)],shade(col,1.35),None);L([(0,-20),(0,23)],shade(trim,1.15),2)
  L([(-7,-8),(0,-2),(7,-8)],glow,2);L([(-6,5),(0,12),(6,5)],glow,2);L([(-3,15),(0,20),(3,15)],glow)
  if kind=='tower':
   for k in range(3):L([(-10,2+k*5),(-3,5+k*5)],'#B4BC94');P([(5,15),(13,14),(13,23),(5,26)],'#9F7651')
  if kind=='stone':L([(-9,-21),(-7,-10),(-12,-4),(-10,8)],'#78857A');L([(7,-10),(4,1),(9,14)],'#212D2A')
 elif kind in('blade','axe','spear','hammer'):
  if kind=='blade':
   P([(-2,5),(2,5),(5,-6),(10,-23),(10,-33),(7,-24),(0,-9)],'#9BAFA7');L([(10,-32),(9,-21),(3,-7)],'#E4E7CF',2);L([(-4,5),(5,5)],trim,2);L([(0,6),(0,15)],'#4F6859',3);L([(0,13),(4,18),(1,23)],glow)
  elif kind=='axe':
   L([(0,31),(0,-33)],'#443D32',4);L([(-1,31),(-1,-33)],'#A18D66',2);P([(-1,-27),(6,-35),(16,-36),(21,-31),(21,-14),(13,-10),(6,-14),(-1,-19)],'#7F928A');P([(19,-33),(21,-30),(21,-15),(16,-11),(15,-14),(18,-21)],'#D3DFCA',None);L([(20,-30),(20,-15),(16,-12)],glow,2);P([(-1,-26),(-10,-26),(-10,-20),(-1,-20)],'#66766E');L([(5,-27),(12,-28),(15,-24)],trim)
  elif kind=='hammer':
   L([(0,0),(0,26)],'#6A5941',3);P([(-10,-9),(8,-9),(11,-5),(8,3),(-9,3),(-12,-2)],'#7E8D7D');L([(-9,-8),(7,-8)],'#BECCA9',2);L([(-4,-8),(-4,2)],trim)
  else:
   L([(0,36),(0,-45)],'#234A3B',3);L([(-1,35),(-1,-45)],'#71957C');P([(0,-59),(5,-46),(2,-38),(-3,-40),(-5,-46)],'#A4B9B1');L([(0,-56),(0,-41)],'#D5E1CD');L([(-4,-37),(4,-37)],trim,3);P([(2,-35),(8,-30),(7,-18),(3,-23)],'#91B9C5')
 elif kind in('medicine','disc','compass'):
  if kind=='medicine':
   P([(-17,-4),(12,-7),(19,-2),(19,15),(-13,18),(-18,12)],'#605038');P([(-17,-4),(12,-7),(18,-3),(-12,2)],'#9F926C');L([(-13,3),(-13,16),(15,12),(15,-1)],'#335647',3);L([(-15,-5),(-15,-15),(12,-17),(14,-6)],'#6B7F5C',3)
   for xx in(-8,0,8):P([(xx,-7),(xx+3,-7),(xx+3,-2),(xx,-2)],glow)
   for xx in(-10,0,10):P([(xx,12),(xx+3,12),(xx+3,16),(xx,16)],'#C5A875')
  elif kind=='disc':
   for ax,ay in[(0,-9),(9,0),(0,9),(-9,0)]:P([(ax-5,ay),(ax-3,ay-5),(ax+3,ay-5),(ax+5,ay),(ax+2,ay+5),(ax-2,ay+5)],'#809B67')
   P([(-4,-4),(4,-4),(5,4),(-5,4)],trim);L([(-2,-1),(2,1),(-1,3)],glow)
  else:
   # distinct two oblique mechanical rings, never a plain clock face
   P([(-12,0),(-9,-8),(0,-12),(10,-7),(13,1),(8,10),(-1,12),(-10,7)],'#51726C');L([(-13,-5),(10,8),(14,4),(-9,-10),(-13,-5)],'#BAC7B7',2);L([(-10,9),(8,-12),(12,-9),(-5,12),(-10,9)],'#93AAA2',2);crystal(0,0,'#54867A')
 else:
  L([(0,36),(0,-42)],'#3B4637',4);L([(-1,36),(-1,-42)],'#A2926B',1.5)
  if kind=='lantern':
   L([(0,-40),(0,-47),(15,-47),(16,-37)],trim,3);P([(10,-36),(21,-36),(24,-30),(22,-17),(11,-17),(8,-29)],'#694D36');P([(11,-31),(20,-31),(21,-21),(12,-21)],glow);L([(9,-33),(22,-33)],'#D4A96A');L([(12,-34),(12,-19)],'#AD8050');L([(19,-34),(19,-19)],'#AD8050');P([(8,-17),(24,-17),(22,-14),(10,-14)],trim);L([(15,-29),(17,-26),(16,-23)],'#FFF2C4',2)
  elif kind=='candle':
   for xx,yy in[(-10,-39),(0,-47),(10,-39)]:
    L([(0,-22),(xx,-30),(xx,yy+9)],trim,2);P([(xx-4,yy+9),(xx+4,yy+9),(xx+3,yy+11),(xx-3,yy+11)],trim);P([(xx-2,yy+1),(xx+2,yy+1),(xx+2,yy+9),(xx-2,yy+9)],'#D0CFB2');P([(xx,yy-6),(xx+2,yy-1),(xx,yy+2),(xx-2,yy-1)],glow)
  elif kind=='chime':
   L([(0,-43),(7,-49),(15,-47),(15,-41)],trim,2);L([(6,-40),(24,-40)],trim,2)
   for xx,hh in[(8,13),(15,19),(22,10)]:L([(xx,-39),(xx,-33)],'#C8CAB0');L([(xx,-33),(xx,-33+hh)],'#BBA572',2);L([(xx-1,-32),(xx-1,-35+hh)],'#E3D4A6')
  elif kind=='thunder':
   L([(0,-28),(-10,-37),(-11,-47)],trim,3);L([(0,-28),(9,-39),(8,-45)],trim,3);L([(0,-28),(0,-48)],trim,3)
   for yy in range(-21,25,6):L([(-3,yy),(2,yy+2)],trim,2)
   L([(-10,-45),(-6,-39),(-2,-44),(2,-38),(8,-43)],glow)
  elif kind=='rainstaff':
   L([(0,-39),(0,32)],'#A5C5BB',2);P([(-2,-34),(-11,-43),(-9,-49),(-3,-42)],'#527E6F');P([(2,-34),(11,-44),(9,-49),(3,-42)],'#81ADA0');crystal(0,-42,glow)
  elif kind=='leafstaff':
   P([(0,-31),(-9,-40),(-7,-50),(3,-55),(8,-47),(7,-38)],glow);L([(0,-33),(0,-50)],'#5B845C');L([(0,-39),(-5,-43)],'#7A9D67');L([(0,-44),(5,-47)],'#7A9D67');L([(-6,-34),(-10,-40)],'#615740',2)
  else:
   L([(0,-32),(-6,-39),(-5,-47)],'#AAB6B0',2);L([(0,-32),(6,-39),(5,-47)],'#AAB6B0',2);crystal(0,-41,glow)
def figure(cid,state='idle',f=0,direction=0,portrait=False,expression='neutral',override=None):
 h=dict(override or BASE[cid]);h['id']=cid;po=pose(state,f,COLS[state],h['weapon']);size=(512,768)if portrait else(96,128);s=2 if portrait else 1;layers={k:Painter(size,s)for k in['shadow','back','body','head','equipment','light']};p=layers['body'];b=layers['back'];hd=layers['head'];eq=layers['equipment'];li=layers['light'];sh=layers['shadow']
 dwarf=h['body']=='dwarf';giant=h['body']=='giant';side=direction in(1,2);front=direction!=3;anatomy=-1 if direction==3 else 1
 if portrait:
  cx=122;foot=363;head_y=66 if not dwarf else 112;headsz=42 if not dwarf else 46;neck=head_y+headsz*.7;shoulder_y=neck+8;hip_y=223 if not dwarf else 251;knee_y=298 if not dwarf else 313;wide=39 if h['body']in('broad','athlete')else 34 if h['body']not in('thin','tall')else 31
  if dwarf:wide=43
  if giant:head_y=54;headsz=49;shoulder_y=101;hip_y=227;wide=42
  u=2.25;legw=15 if h['g']=='f'else 17;armw=16 if h['g']=='f'else 18
 else:
  cx=47;foot=115;head_y=31 if not dwarf else 43;headsz=22 if not dwarf else 23;neck=head_y+15;shoulder_y=neck+5;hip_y=82 if not dwarf else 88;knee_y=100 if not dwarf else 103;wide=13 if h['body']in('broad','athlete')else 11 if h['body']not in('thin','tall')else 10
  if dwarf:wide=16
  if giant:head_y=26;headsz=25;shoulder_y=46;hip_y=81;wide=18
  u=.83;legw=7 if h['g']=='f'else 8;armw=7 if h['g']=='f'else 8
 if side:wide*=.64
 stride=po['stride']*(2.5 if portrait else 1);crouch=po['crouch']*s*.6;lean=(po['lean']-po['hurt'])*(.8 if not portrait else 1.5);death=po['death'];lean+=death*(17 if not portrait else 35);crouch+=death*(26 if not portrait else 68)
 head_y+=crouch;shoulder_y+=crouch+po['breathe']*.8;hip_y+=crouch*.55;knee_y+=death*3;head_x=cx+lean;chest_x=cx+lean*.65;waist_x=cx+lean*.25;frontsign=-1 if direction==1 else 1
 coat=h['coat'];trim=h['trim'];skin=h['skin'];lightcoat=mix(coat,'#C7D5A3',.32);shadowcoat=shade(coat,.64);robe=h.get('robe',cid[0]in('F','H','S')and cid not in('F3','H2','S1','S3'));armor=h.get('armor',cid[0]=='D' or cid in('W2','W3','H3'));boots='#4C4438';steel='#82958A'
 sh.ellipse((cx-wide*1.2,foot-2,cx+wide*1.3,foot+4),'#0B20204A')
 # Tail count is exactly one. Fox tail is not duplicated by cape panels.
 if h['race']in('wolf','fox'):
  fur=h.get('fur',skin);tx=cx-wide*.8*anatomy;ty=hip_y
  b.poly([(tx,ty),(tx-wide*1.45,ty+6),(tx-wide*1.6,ty+20),(tx-wide*1.45,ty+27),(tx-wide*.8,ty+17),(tx+2,ty+7)],fur)
  b.poly([(tx-wide*1.6,ty+20),(tx-wide*1.45,ty+27),(tx-wide*1.1,ty+21),(tx-wide*1.4,ty+16)],'#D8C9AB'if h['race']=='fox'else shade(fur,.65),None)
  b.line([(tx-wide*.4,ty+5),(tx-wide*1.4,ty+12),(tx-wide*1.45,ty+20)],mix(fur,'#D4D9C0',.25),2*u)
 if h['race']=='wing':
  for sg in(-1,1):
   wx=chest_x+sg*wide*.6;wy=shoulder_y+3*u;span=(31 if portrait else 17);sweep=(13 if portrait else 5)*po['breathe'];col=h['wings'];wingheight=(79 if portrait else 29)
   b.poly([(wx,wy),(wx+sg*span*.6,wy-10*u),(wx+sg*span,wy-wingheight*.5-sweep),(wx+sg*span*1.25,wy-wingheight*.65-sweep),(wx+sg*span*1.1,wy+18*u),(wx+sg*span*.3,wy+30*u)],shade(col,.65))
   for j in range(8):
    q=j/7;xx=wx+sg*(span*.2+span*.8*q);yy=wy-10*u-q*wingheight*.45-sweep*q;endx=xx+sg*5*u;endy=wy+24*u-j*2.2*u
    b.poly([(xx-2*u,yy),(xx+3*u,yy-3*u),(endx+sg*3*u,endy),(endx,endy+5*u),(xx,yy+9*u)],col)
    b.line([(xx,yy+2*u),(endx,endy-2*u)],mix(col,'#EDE4C2',.45),u)
    if cid=='W3':b.line([(endx,endy-5*u),(endx,endy+3*u)],'#73634F',2*u)

 if h['hairdo']in('long','longbob','curl','pony'):
  hairend=hip_y if h['hairdo']=='long'else shoulder_y+20*u if h['hairdo']in('curl','longbob')else shoulder_y+26*u
  if h['hairdo']!='pony':
   b.poly([(head_x-9*u,head_y),(head_x+10*u,head_y),(head_x+13*u,hairend-5*u),(head_x+6*u,hairend),(head_x-5*u,hairend-2*u),(head_x-13*u,hairend-6*u)],shade(h['hair'],.72))
   for sg in(-1,1):
    for j in range(3):b.line([(head_x+sg*(7+j*2)*u,head_y+7*u),(head_x+sg*(8+j*2)*u,hairend-5*u)],mix(h['hair'],'#D7DCBC',.2),u)
  else:
   b.poly([(head_x+7*u,head_y+2*u),(head_x+14*u,head_y+6*u),(head_x+17*u,hairend),(head_x+10*u,hairend-3*u),(head_x+9*u,head_y+8*u)],h['hair']);b.line([(head_x+11*u,head_y+7*u),(head_x+14*u,hairend-4*u)],shade(h['hair'],1.12),u)
 # cape silhouettes are cut independently per character rather than recolored uniforms.
 cape=cid in('A2','A3','D2','W1','H2','S1','S3')
 if cape:
  end=hip_y+(18*u if cid=='H2'else 4*u if cid=='A3'else 0)
  ccol='#8E4637'if cid=='A2'else'#C3CCC8'if cid in('A3','D2')else trim if cid in('S3','H2')else coat
  b.poly([(chest_x-wide-4*u,shoulder_y),(chest_x+wide+4*u,shoulder_y),(waist_x+wide+10*u,end),(waist_x+4*u,end-4*u),(waist_x,end+5*u),(waist_x-wide-8*u,end-2*u)],shade(ccol,.82))
  for sg in(-1,1):b.line([(chest_x+sg*wide,shoulder_y+4*u),(waist_x+sg*(wide+5*u),end-4*u)],mix(ccol,'#D5D3B4',.25),2*u)
 # articulated knees/ankles move oppositely; grounded feet retain common floor.
 for sg in(-1,1):
  xpos=waist_x+sg*wide*.46;delta=stride*sg;ank=(cx+sg*wide*.60+delta*.50,foot-abs(delta)*.22);kne=(xpos+delta*.36,knee_y-abs(delta)*.18);hip=(xpos,hip_y)
  if death:ank=(cx+sg*(wide+death*7),foot);kne=(xpos+sg*death*12,knee_y-4*death)
  p.limb(hip,kne,legw+u,'#4C574A'if not armor else shade(trim,.67),armor);p.limb(kne,ank,legw,'#4B5044'if not armor else trim,armor)
  p.poly([(ank[0]-legw*.52,ank[1]-5*u),(ank[0]+legw*.45,ank[1]-5*u),(ank[0]+legw*.7+2*u,ank[1]+u),(ank[0]-legw*.7,ank[1]+u)],boots)
  p.line([(ank[0]-legw*.5,ank[1]-4*u),(ank[0]+legw*.4,ank[1]-4*u)],trim,1.4*u)
  if h['race']=='wolf':
   for j in range(3):p.line([(ank[0]-legw*.4+j*legw*.3,ank[1]),(ank[0]-legw*.4+j*legw*.3+u,ank[1]+2*u)],'#D0CCB4',u)
 # torso / layered tunic
 waistw=wide*.72 if h['g']=='f'and not dwarf else wide*.85
 p.poly([(chest_x-wide,shoulder_y),(chest_x+wide,shoulder_y),(waist_x+waistw,hip_y),(waist_x-waistw,hip_y)],coat)
 p.poly([(chest_x-wide+2*u,shoulder_y+2*u),(chest_x-2*u,shoulder_y+4*u),(waist_x-3*u,hip_y-3*u),(waist_x-waistw+2*u,hip_y-2*u)],lightcoat,None)
 p.poly([(chest_x+wide*.5,shoulder_y+4*u),(chest_x+wide,shoulder_y+3*u),(waist_x+waistw,hip_y),(waist_x+waistw*.4,hip_y-3*u)],shadowcoat,None)
 if robe:
  end=foot-8*u if cid=='H3'else knee_y+4*u;flare=wide*1.1+(3*u if cid=='F1'else 0)
  p.poly([(waist_x-waistw,hip_y-3*u),(waist_x+waistw,hip_y-3*u),(waist_x+flare,end),(waist_x+4*u,end+2*u),(waist_x,end-9*u),(waist_x-5*u,end+3*u),(waist_x-flare,end-u)],coat)
  for j in(-1,0,1):p.poly([(waist_x+j*wide*.6,hip_y),(waist_x+j*flare*.7-2*u,end-3*u),(waist_x+j*flare*.7+u,end-2*u)],lightcoat if j==-1 else shadowcoat,None)
  p.line([(waist_x-flare+3*u,end-3*u),(waist_x-5*u,end),(waist_x,end-9*u)],trim,u)
 if cid=='W2':
  end=knee_y+2*u;p.poly([(chest_x-wide*.7,shoulder_y+2*u),(chest_x+wide*.7,shoulder_y+2*u),(waist_x+wide*.85,end),(waist_x+3*u,end+2*u),(waist_x,end-8*u),(waist_x-4*u,end+2*u),(waist_x-wide*.85,end)],'#65432F');p.line([(chest_x-wide*.5,shoulder_y+3*u),(waist_x-wide*.65,end-3*u)],'#99704A',2*u)
 if armor:
  p.poly([(chest_x-wide,shoulder_y),(chest_x,shoulder_y+4*u),(chest_x+wide,shoulder_y),(waist_x+waistw,hip_y-7*u),(waist_x,hip_y-3*u),(waist_x-waistw,hip_y-7*u)],'#3F4647'if cid=='D3'else shade(trim,.78))
  p.line([(chest_x-wide+u,shoulder_y+u),(chest_x,shoulder_y+5*u),(chest_x+wide-u,shoulder_y+u)],shade(trim,1.35),2*u);p.line([(chest_x,shoulder_y+5*u),(waist_x,hip_y-5*u)],trim,u)
  if cid=='D1':
   for z in range(3):p.line([(chest_x-wide*.7,shoulder_y+(9+z*5)*u),(chest_x,shoulder_y+(12+z*5)*u),(chest_x+wide*.7,shoulder_y+(9+z*5)*u)],'#9F7651',u)
 # distinct collars / overlays / pockets
 p.poly([(head_x-4*u,shoulder_y-5*u),(head_x+4*u,shoulder_y-5*u),(chest_x+6*u,shoulder_y+3*u),(chest_x,shoulder_y+7*u),(chest_x-6*u,shoulder_y+3*u)],'#BCBCA4')
 if cid=='H1':
  for sg in(-1,1):p.poly([(chest_x+sg*5*u,shoulder_y),(chest_x+sg*wide,shoulder_y),(waist_x+sg*waistw,hip_y+7*u),(waist_x+sg*3*u,hip_y+4*u)],'#DADBC8');p.line([(chest_x+sg*6*u,shoulder_y+4*u),(waist_x+sg*5*u,hip_y+2*u)],'#B6C4A0')
 if cid=='F1':
  p.poly([(chest_x-wide-3*u,shoulder_y),(chest_x,shoulder_y-3*u),(chest_x+wide+3*u,shoulder_y),(chest_x+wide+2*u,shoulder_y+8*u),(chest_x,shoulder_y+6*u),(chest_x-wide-2*u,shoulder_y+8*u)],'#263F32')
  for yy in(10,15):p.ellipse((chest_x-u,shoulder_y+yy*u,chest_x+u,shoulder_y+(yy+2)*u),trim)
 if cid=='F2':
  for sg in(-1,1):
   for j in range(3):p.poly([(chest_x+sg*wide,shoulder_y+j*3*u),(chest_x+sg*(wide+6*u),shoulder_y+(j*3+4)*u),(chest_x+sg*(wide+2*u),shoulder_y+(j*3+7)*u)],mix(coat,trim,j*.2));
 if cid in('A1','W1','A3','S1'):
  p.line([(chest_x-wide*.7,shoulder_y+2*u),(waist_x+waistw*.7,hip_y-3*u)],'#5C4E3B',3*u);p.line([(chest_x-wide*.7,shoulder_y+u),(waist_x+waistw*.7,hip_y-4*u)],'#9D8B63',u)
 p.line([(waist_x-waistw,hip_y-2*u),(waist_x+waistw,hip_y-2*u)],'#4C3E2F',4*u);p.poly([(waist_x-2*u,hip_y-4*u),(waist_x+3*u,hip_y-4*u),(waist_x+3*u,hip_y),(waist_x-2*u,hip_y)],'#B8A375')
 if cid=='S1':
  for j in range(7):p.poly([(waist_x-wide+j*wide/3,hip_y+u),(waist_x-wide+j*wide/3+3*u,hip_y+u),(waist_x-wide+j*wide/3+u,hip_y+8*u)],coat)

 # Tailored garment construction: seams, cloth tension folds, fasteners, repaired panels.
 if not armor:
  for sg in(-1,1):
   p.line([(chest_x+sg*(wide-3*u),shoulder_y+7*u),(waist_x+sg*(waistw-3*u),hip_y-7*u)],shade(coat,.76),u)
   p.poly([(chest_x+sg*wide*.5,shoulder_y+12*u),(chest_x+sg*wide*.35,shoulder_y+18*u),(waist_x+sg*wide*.3,hip_y-10*u)],mix(coat,'#D6D7B2',.22),None)
  p.line([(chest_x+2*u,shoulder_y+8*u),(waist_x+u,hip_y-6*u)],shade(coat,.54),u)
  for k in range(3):
   yy=hip_y-(7+k*3)*u;p.line([(waist_x-wide*.45,yy),(waist_x-2*u,yy+u)],mix(coat,'#ADB78B',.3),u)
 if portrait:
  # Stitched edge clusters follow garment cut instead of random image noise.
  for yy in range(round(shoulder_y+18),round(hip_y-10),7):
   frac=(yy-shoulder_y)/(hip_y-shoulder_y);edge=wide*(1-frac)+waistw*frac
   p.line([(chest_x-edge+4,yy),(chest_x-edge+5,yy+2)],mix(coat,trim,.32),.55)
 if cid in('A1','A2','A3','F3','W1','W2','H1','H2','H3','S1','S2','S3'):
  for j in range(2 if cid not in('F3','A2')else 3):
   xx=waist_x-wide*.6+j*7*u;p.poly([(xx-2*u,hip_y),(xx+3*u,hip_y),(xx+3*u,hip_y+6*u),(xx-2*u,hip_y+7*u)],'#725D42');p.line([(xx-2*u,hip_y+2*u),(xx+3*u,hip_y+2*u)],'#AC956A',u);p.rect((xx,hip_y+3*u,xx+u,hip_y+4*u),'#D0B57F')
 if armor:
  for sg in(-1,1):
   xx=chest_x+sg*(wide-2*u);p.ellipse((xx-u,shoulder_y+5*u,xx+u,shoulder_y+7*u),'#C2C8AC')
   p.line([(chest_x+sg*(wide-4*u),shoulder_y+8*u),(waist_x+sg*(waistw-3*u),hip_y-10*u)],shade(trim,1.1),u)
 # arms articulated per action, anatomical hand names stable across facing.
 hands={}; elbows={};shoulders={}
 for own,sg0 in[('R',-1),('L',1)]:
  sg=sg0*anatomy;should=(chest_x+sg*wide,shoulder_y+3*u);el=(should[0]+sg*5*u,shoulder_y+19*u);ha=(el[0]+sg*u,shoulder_y+33*u)
  if portrait:el=(should[0]+sg*9,shoulder_y+48);ha=(el[0]+sg*4,shoulder_y+93)
  if state=='walk':el=(el[0]-sg0*stride*.3,el[1]-sg0*stride*.2);ha=(ha[0]-sg0*stride*.7,ha[1]-sg0*stride*.4)
  if h['weapon']=='bow'and state=='attack':
   if own=='L':el=(chest_x+sg*(wide+11*u),shoulder_y+10*u);ha=(chest_x+sg*(wide+16*u),shoulder_y+8*u)
   else:el=(chest_x+sg*(wide+8*u+po['draw']*5*u),shoulder_y+13*u);ha=(chest_x+sg*(3+po['draw']*9)*u,shoulder_y+6*u)
  elif h['weapon']in('dual','axe','spear')and state=='attack':
   ang=(-1.8+po['t']*4.5)*(-1 if own=='R'else 1);el=(should[0]+math.sin(ang)*13*u,should[1]+math.cos(ang)*13*u);ha=(el[0]+math.sin(ang+.5)*14*u,el[1]+math.cos(ang+.5)*14*u)
  elif h['weapon']in('tower','shield','stone')and state=='attack':
   if own=='L':el=(should[0]+sg*7*u+po['impact']*4*u,should[1]+12*u);ha=(el[0]+sg*2*u+po['impact']*6*u,el[1]+8*u)
  elif state in('attack','skill'):
   lift=po['draw']if state=='attack'else po['cast'];el=(el[0]+sg*lift*3*u,el[1]-lift*7*u);ha=(ha[0]+sg*lift*5*u,ha[1]-lift*14*u)
  if portrait:
   # Per-class authored presentation poses, independent from battle idle.
   if h['weapon'] in('bow','tower','shield','stone','lantern')and own=='L':el=(should[0]+18,shoulder_y+52);ha=(el[0]+8,el[1]+29)
   if cid in('F1','F2','H1','S1')and own!=h['hand']:el=(should[0]+sg*18,shoulder_y+45);ha=(el[0]+sg*24,el[1]-8)
   if cid in('H2','S2','S3')and own==h['hand']:el=(should[0]+sg*8,shoulder_y+47);ha=(chest_x+sg*17,shoulder_y+74)
   if cid in('W2','W3','H3'):el=(should[0]+sg*10,shoulder_y+50);ha=(chest_x+sg*16,shoulder_y+65+(sg*16 if cid=='H3'else 0))
  if h['weapon'] in ('crossbow','axe','spear','candle'):
   # Both hands attach to the same physical prop; limb joints are solved to its grip locations.
   gr_angle=(-1.1+po['t']*2.3) if state=='attack'and h['weapon']in('axe','spear') else (-.35 if portrait and h['weapon']=='axe'else .12 if portrait and h['weapon']=='spear'else 0)
   mx=chest_x+(5*u if h['weapon']!='crossbow'else -6*u);my=shoulder_y+(27*u if not portrait else 74)-(po['impact']*6*u if state=='attack'else 0)
   if portrait and h['weapon']in('candle','spear'):mx=chest_x+(38 if h['weapon']=='candle'else 28)
   if h['weapon']=='crossbow':ha=(mx+(17*u if own=='L'else 0),my)
   else:
    delta=(-17*u if own=='R'else 0) if h['weapon']!='spear'else(-17*u if own=='L'else 0)
    ha=(mx-math.sin(gr_angle)*delta,my+math.cos(gr_angle)*delta)
   el=((should[0]+ha[0])*.5+sg*4*u,(should[1]+ha[1])*.5+6*u)
  if death:el=(should[0]+sg*3*u,should[1]+7*u);ha=(el[0]+sg*2*u,min(el[1]+10*u,92 if not portrait else 300))
  if not portrait:ha=(max(22,min(70,ha[0])),ha[1])
  sleeves=coat if cid not in('D1','D2','D3','W2','W3')else trim;p.limb(should,el,armw,sleeves,armor);p.limb(el,ha,armw*.8,shade(sleeves,.88),armor);p.line([(el[0]-3*u,el[1]),(el[0]+3*u,el[1])],trim,u);p.hand(ha,skin);hands[own]=ha;elbows[own]=el;shoulders[own]=should
 # Wardrobe's fixed asymmetric identifying details.
 ownleft=1*anatomy
 if cid=='W1':
  xx,yy=shoulders['R'];p.line([(xx-3*u,yy),(xx+3*u,yy+4*u)],'#C2BEA8',5*u);p.line([(xx-3*u,yy+3*u),(xx+3*u,yy+7*u)],'#9D9E8B',u);p.poly([(chest_x+5*u*anatomy,shoulder_y+8*u),(chest_x+9*u*anatomy,shoulder_y+6*u),(chest_x+7*u*anatomy,shoulder_y+13*u)],h['glow'])
 if cid=='F3':
  xx,yy=shoulders['L'];b.poly([(xx-5*u,yy-9*u),(xx+5*u,yy-10*u),(xx+7*u,yy+2*u),(xx-6*u,yy+3*u)],'#866342');b.line([(xx-4*u,yy-7*u),(xx+4*u,yy-7*u)],'#A7BAB1',3*u);b.line([(xx,yy+3*u),(xx+4*u,hip_y),(waist_x,hip_y)],'#B68E56',u)
 if cid=='D3':
  xx,yy=shoulders['R'];p.poly([(xx-4*u,yy-7*u),(xx+4*u,yy-7*u),(xx+3*u,yy+5*u),(xx-3*u,yy+5*u)],'#827958');p.rune(xx,yy-1*u,'#C2BE8C',u)
 if cid=='S2':
  xx,yy=shoulders['L'];p.poly([(xx-5*u,yy-2*u),(xx+4*u,yy-3*u),(xx+5*u,yy+6*u),(xx,yy+11*u),(xx-5*u,yy+6*u)],'#B7AC84');p.line([(xx-3*u,yy+2*u),(xx-u,yy+2*u)],'#4C5C40');p.line([(xx+u,yy+2*u),(xx+3*u,yy+2*u)],'#4C5C40');p.rune(xx,yy-2*u,'#7C805B',u*.5)
 if cid=='H1':
  xx=waist_x+ownleft*(waistw+3*u);p.poly([(xx-5*u,hip_y+u),(xx+5*u,hip_y),(xx+6*u,hip_y+10*u),(xx-5*u,hip_y+11*u)],'#7F6246');p.line([(xx-5*u,hip_y+3*u),(xx+5*u,hip_y+3*u)],'#B6A47B',u)
 p.badge(chest_x+anatomy*wide*.45,shoulder_y+10*u)
 h['braid_count']=max(7,round((hip_y-head_y-12)/(headsz/24)/4))
 # Head and hair separate source layer, not scaled from a sprite for portrait output.
 face(hd,head_x,head_y,headsz,h,direction,blink=state=='idle'and f==5,expr=expression)
 if not front:
  # Rear straps and hair deliberately obscure front face details, maintaining true rear pose.
  p.line([(chest_x-wide*.6,shoulder_y),(waist_x+wide*.5,hip_y)],'#756749',3*u)
 hand=h['hand'];main=hands['R'if h['weapon']=='spear'else 'L'if hand in('L','both')else'R'];ang=0
 if state=='attack'and h['weapon']in('axe','spear','dual'):ang=(-1.1+po['t']*2.3)
 if portrait:ang=.10 if h['weapon']in('bow','lantern','rainstaff','leafstaff','candle','chime')else-.35 if h['weapon']=='axe'else.12 if h['weapon']=='spear'else 0
 if h['weapon']=='dual':
  equipment(eq,'blade',hands['R'],h,u*.85 if not portrait else u,-.65+po['impact']*1.6);equipment(eq,'blade',hands['L'],h,u*.85 if not portrait else u,.55-po['impact']*1.6)
 else:equipment(eq,h['weapon'],main,h,u*.83 if h['weapon']=='bow'and not portrait else u*.8 if h.get('enemy')and h['weapon']=='axe'else u,ang,po['draw'])
 if h['weapon']in('tower','shield'):equipment(eq,'hammer',hands['R'],h,u,.18)
 if h['weapon']=='compass':equipment(eq,'runestaff',hands['R'],h,u,0)
 if h['weapon']=='medicine':
  hx,hy=hands['R'];eq.poly([(hx-3*u,hy-8*u),(hx+3*u,hy-8*u),(hx+3*u,hy-4*u),(hx+5*u,hy),(hx+4*u,hy+5*u),(hx-4*u,hy+5*u),(hx-5*u,hy),(hx-3*u,hy-4*u)],'#A9D5C4');eq.line([(hx-3*u,hy-7*u),(hx+3*u,hy-7*u)],'#A78A57',2*u)
 if state=='skill'or portrait and cid in('F1','F2','H1'):
  hx,hy=hands['R'if hand=='L'else'L'];power=po['cast']if state=='skill'else.45
  for k in range(5):
   a=k*math.tau/5+po['t']*math.tau;xx=hx+math.cos(a)*9*u;yy=hy-7*u+math.sin(a)*5*u;li.poly([(xx,yy-2*u),(xx+u,yy),(xx,yy+2*u),(xx-u,yy)],h['glow'],None)
 if portrait:
  for mat in ('back','body','equipment'):
   material_bevel(layers[mat].im)
 result=Image.new('RGBA',size)
 for name in layers:result.alpha_composite(layers[name].im)
 return result,{name:pa.im for name,pa in layers.items()}
def quadruped(eid,state,f,direction):
 p=Painter((96,128));n=int(eid[-1]);t=f/COLS[state];ph=t*math.tau;walk=math.sin(ph)*6 if state=='walk'else 0;atk=math.sin(t*math.pi)*5 if state=='attack'else 0;fur='#64766B';p.ellipse((21,111,76,119),'#10232160');side=direction in(1,2);sg=-1 if direction==1 else 1;fly=n==4;floor=96 if fly else 115;breath=math.sin(ph)*1.3;flinch=math.sin(t*math.pi)*4 if state=='hurt'else 0
 for j in range(4):
  xx=(32 if j<2 else 63)if side else(34 if j%2 else 61);yy=(82 if side else 78 if j<2 else 93);stride=walk*(-1 if j%2 else 1);kne=(xx+stride,yy+12);foot=(xx+stride*.5,floor-abs(stride)*.4-(7 if not side and j<2 else 0));p.limb((xx,yy),kne,7,shade(fur,.76));p.limb(kne,foot,5,fur);p.line([(foot[0]-3,foot[1]),(foot[0]+4,foot[1])],'#AAB7A1',2)
 if side:
  p.poly([(20,77),(31,67),(61,69),(75,79),(74,94),(61,100),(33,97),(20,88)],fur);p.poly([(25,75),(34,69),(57,72),(64,78),(33,81)],shade(fur,1.27),None);tx=48-sg*27;p.line([(tx,78),(tx-sg*10,66),(tx-sg*13,55)],shade(fur,.8),7);p.line([(tx,76),(tx-sg*10,64)],shade(fur,1.24),2);hx=48+sg*(18+atk*.65-flinch*.5);hy=60+breath+flinch
 else:
  p.poly([(33,68),(47,60),(62,68),(68,84),(64,101),(47,106),(32,99),(28,82)],fur);p.poly([(35,69),(46,64),(51,70),(43,96),(34,96),(31,82)],shade(fur,1.25),None);p.line([(48,66),(43,52),(48,44)],shade(fur,.8),7);hx=48+flinch*.4;hy=(52-atk*.5 if direction==3 else 78+atk)+breath+flinch
 # separately drawn front, side and rear heads; no image or coordinate mirroring.
 p.poly([(hx-14,hy+3),(hx-11,hy-12),(hx-6,hy-20),(hx-1,hy-11),(hx+7,hy-12),(hx+13,hy-20),(hx+15,hy-7),(hx+17,hy+8),(hx+9,hy+19),(hx-8,hy+18)],fur)
 p.poly([(hx-9,hy-10),(hx-5,hy-16),(hx-4,hy-8)],'#B4BFA9');p.poly([(hx+8,hy-9),(hx+12,hy-16),(hx+12,hy-7)],'#A5B39E')
 if side:
  p.poly([(hx+sg*2,hy+5),(hx+sg*18,hy+8),(hx+sg*22,hy+13),(hx+sg*16,hy+18),(hx+sg*1,hy+16)],'#A6B29C');p.poly([(hx+sg*18,hy+8),(hx+sg*23,hy+10),(hx+sg*22,hy+13),(hx+sg*18,hy+13)],'#263A31');p.line([(hx+sg*5,hy),(hx+sg*10,hy-1)],'#D7B281',2);p.line([(hx+sg*8,hy+15),(hx+sg*19,hy+15)],'#48604F')
 elif direction==0:
  p.poly([(hx-7,hy+5),(hx+7,hy+5),(hx+10,hy+13),(hx+5,hy+19),(hx-5,hy+19),(hx-10,hy+13)],'#ABB9A1');p.poly([(hx-4,hy+8),(hx+4,hy+8),(hx+3,hy+12),(hx-3,hy+12)],'#263A31');p.line([(hx-10,hy+1),(hx-5,hy+2)],'#D7B281',2);p.line([(hx+5,hy+2),(hx+10,hy+1)],'#D7B281',2)
 else:
  for j in range(5):p.line([(hx-10+j*5,hy-5),(hx-8+j*4,hy+12)],shade(fur,1.22))
 if n==3:
  for x,y in([(35,72),(47,71),(59,74)]if side else[(34,68),(47,65),(60,68)]):p.poly([(x-4,y+7),(x,y-12),(x+8,y+4),(x+5,y+14)],'#82988B');p.line([(x,y-9),(x+5,y+2)],'#C3CDB1')
 if fly:
  for sd in(-1,1):
   for j in range(4):p.poly([(48+sd*8,76),(48+sd*(23+j*3),39+j*5-math.sin(ph)*7),(48+sd*(31+j*3),48+j*6-math.sin(ph)*7),(48+sd*10,87+j)],mix('#405C56','#97B09D',j*.1))
 if state=='hurt':p.line([(34,45),(39,48)],'#E8E4BF',2)
 if state=='death':
  # Lower individual body segments by squashing only the anatomical body region; shadow stays registered.
  body=p.im.crop((0,20,96,116));hh=max(20,int(96*(1-t*.64)));q=Image.new('RGBA',(96,128));q.alpha_composite(body.resize((96,hh),Image.Resampling.NEAREST),(0,116-hh));return q
 return p.im

def beast(eid,state='idle',f=0,direction=0):
 p=Painter((96,128));n=int(eid[-1]);fam='Wf'if eid.startswith('Wf')else eid[0];t=f/COLS[state];ph=t*math.tau;atk=math.sin(t*math.pi)if state=='attack'else 0;death=t if state=='death'else 0;po=pose(state,f,COLS[state],'beast');p.ellipse((20,111,78,119),'#10232160')
 if fam=='L':
  c=['#5F8E58','#70A86C','#67A3A1','#5EA7AD','#537B49','#7E9FAE','#568F75'][n-1];cx=48;cy=84;bob=math.sin(ph)*2
  if n==4:
   cy=60+bob
   for j in range(5):
    x=27+j*10;p.line([(x,cy+14),(x+math.sin(ph+j)*6,cy+27),(x-4,cy+40)],shade(c,.8),3);p.line([(x,cy+15),(x+math.sin(ph+j)*6,cy+27)],shade(c,1.4))
   p.poly([(27,cy-18),(40,cy-26),(57,cy-26),(72,cy-13),(75,cy+9),(65,cy+20),(44,cy+23),(28,cy+13),(23,cy-2)],c);p.poly([(29,cy-11),(40,cy-20),(54,cy-21),(58,cy-15),(40,cy-13),(32,cy+1)],shade(c,1.4),None);p.ellipse((39,cy-2,61,cy+15),shade(c,.58));p.ellipse((44,cy+2,54,cy+10),'#DEF1BE')
  elif n==6:
   thrust=atk*7;flinch=math.sin(t*math.pi)*4 if state=='hurt'else 0;bob=math.sin(ph)*(2 if state!='walk'else 3);dx=(-1 if direction==1 else 1 if direction==2 else 0)*(thrust-flinch);cy=76+bob
   verts=[(48+dx,38+bob-thrust),(72+dx*.7,58+bob),(78+dx*.4,92+bob),(59,112),(29,108),(17+dx*.4,80+bob),(24+dx*.7,54+bob)];p.poly(verts,'#76969D')
   for j in range(len(verts)):
    a=verts[j];b=verts[(j+1)%len(verts)];p.poly([(48+dx*.4,cy),a,b],[shade(c,.6),shade(c,1.3),shade(c,.85),shade(c,1.15)][j%4]);p.line([(48+dx*.4,cy),a],'#CBD3B5')
   p.poly([(48+dx*.4,cy-15-thrust*.4),(59+dx*.4,cy-1),(49+dx*.4,cy+16),(37+dx*.4,cy)],mix('#D7D9AC','#F4E8B1',atk*.4));p.line([(48+dx*.4,cy-12),(48+dx*.4,cy+10)],'#f4edc4')
  else:
   width=34 if n>=5 else 29;top=58 if n!=2 else 49;yy=113
   if n==2:
    pts=[(18,yy),(16,94),(25,85),(37,84),(43,68-atk*13),(39,57-atk*13),(44,47-atk*13),(56,47-atk*13),(63,54-atk*13),(61,65-atk*13),(53,73),(58,87),(73,94),(77,yy)]
   else:pts=[(cx-width,yy),(cx-width-2,97+bob),(cx-width+7,top+16+bob),(cx-15,top+bob),(cx+5,top-5+bob),(cx+width-9,top+9+bob),(cx+width,95+bob),(cx+width+2,yy),(cx+14,118),(cx-16,117)]
   p.poly(pts,c);p.poly([(cx-width+5,102),(cx-width+9,top+20+bob),(cx-10,top+6+bob),(cx+3,top+3+bob),(cx+8,top+9+bob),(cx-8,top+14+bob),(cx-17,92),(cx-20,108)],shade(c,1.34),None);p.poly([(cx+13,top+12+bob),(cx+width-2,96+bob),(cx+width-4,110),(cx+12,113),(cx+15,100)],shade(c,.68),None)
   p.ellipse((37,88,61,109),shade(c,.5));p.ellipse((40,89,57,105),'#CEE4A2');p.ellipse((44,91,51,99),'#EDF5C5');p.line([(23,106),(34,113),(58,113),(70,108)],shade(c,1.2),2)
   for j in range(8):
    x=26+(j*11)%48;y=85+(j*7)%25;p.rect((x,y,x+2,y+1),shade(c,1.18))
   if n==3:
    for x,y,ss in[(26,80,1),(41,65,1.3),(57,69,1.1),(69,85,.9)]:
     p.poly([(x,y-16*ss),(x+6*ss,y-7*ss),(x+5*ss,y+9*ss),(x,y+13*ss),(x-6*ss,y+4*ss),(x-5*ss,y-8*ss)],'#81B6AA');p.line([(x,y-14*ss),(x,y+10*ss)],'#D9E7C5',2)
   if n==5:
    for x,y,rr in[(24,91,8),(68,91,7),(39,69,6),(59,73,5)]:p.ellipse((x-rr,y-rr,x+rr,y+rr),shade(c,.8),shade(c,1.3));p.ellipse((x-rr+3,y-rr+2,x+1,y+1),'#B9CD7A')
   if n==7:
    for x,hh in[(24,18),(36,30),(49,34),(61,27),(73,17)]:
     p.line([(x,71),(x-3,71-hh),(x+1,66-hh)],'#817757',5);p.line([(x-1,67-hh),(x+3,62-hh)],'#C0BF86',2)
    p.poly([(43,58),(49,49),(55,58),(49,70)],'#C5D89D');p.line([(26,72),(69,72)],'#A5AE75',3)
 elif fam=='Wf' and n in(1,3,4):
  # Four separate limb chains, torso stretch and neck recoil give a real gait.
  fur='#64766B';lx=48+atk*5;ty=82+abs(math.sin(ph*2))*2;sg=-1 if direction==1 else 1
  for j in range(4):
   sx=32 if j<2 else 65;offset=math.sin(ph+(0 if j%2 else math.pi))*8 if state=='walk'else 0;z=2 if j%2 else 0;p.limb((sx,ty),(sx+offset,ty+15),7,shade(fur,.7+z*.1));p.limb((sx+offset,ty+15),(sx+offset*.6,114-abs(offset)*.2),5,fur);p.line([(sx+offset*.6-3,114),(sx+offset*.6+6,114)],'#9AA58D',3)
  p.poly([(22,77),(32,66),(59,68),(74,78),(75,95),(61,99),(36,96),(20,87)],fur);p.poly([(25,76),(35,68),(58,71),(64,77),(32,80)],shade(fur,1.3),None);p.line([(69,77),(80,68),(85,55)],fur,7);p.line([(71,75),(79,68)],shade(fur,1.3),2)
  hx=25-atk*5;hy=61+atk*3;p.poly([(hx-10,hy+3),(hx-8,hy-10),(hx-4,hy-16),(hx+1,hy-7),(hx+12,hy-10),(hx+15,hy-17),(hx+18,hy-5),(hx+20,hy+12),(hx+12,hy+22),(hx-3,hy+18),(hx-15,hy+12)],fur);p.poly([(hx-12,hy+8),(hx-1,hy+5),(hx+9,hy+11),(hx+5,hy+17),(hx-8,hy+16)],'#A7B19B');p.rect((hx-14,hy+8,hx-10,hy+12),'#26352F');p.line([(hx-1,hy),(hx+5,hy-1)],'#D9AB81',2);p.line([(hx-6,hy+14),(hx+4,hy+15)],'#43534A')
  if n==3:
   for x in(38,49,60):p.poly([(x,72),(x+3,57),(x+10,70),(x+8,85)],'#81968D');p.line([(x+3,60),(x+8,72)],'#B7C3AB')
  if n==4:
   for sgn in(-1,1):
    xx=48+sgn*6;p.poly([(xx,74),(xx+sgn*18,48-math.sin(ph)*5),(xx+sgn*35,40-math.sin(ph)*6),(xx+sgn*28,65),(xx+sgn*17,79)],'#5C7273');p.line([(xx,74),(xx+sgn*17,56),(xx+sgn*31,44)],'#B2BBB0',2)
 else:raise ValueError(eid)
 if death:
  # Physical collapse through row remapping (body squash), never whole-frame rotation.
  upper=p.im.crop((0,20,96,116));sc=upper.resize((96,max(3,int(96*(1-death*.65)))),Image.Resampling.NEAREST);out=Image.new('RGBA',(96,128));out.alpha_composite(sc,(0,116-sc.height));p.im=out
 return p.im

def enemy_v2(eid,state='idle',f=0,direction=0):
 n=int(eid[-1]);fam='Wf'if eid.startswith('Wf')else eid[0]
 if fam=='Wf'and n in(1,3,4):return quadruped(eid,state,f,direction)
 if fam=='L':return beast(eid,state,f,direction)
 colors={'G':('#8B9D60','#827149','#414C34','#BDA36A'),'Wf':('#747D6D','#42574B','#273F36','#A8B18E'),'P':('#9EB9A8','#667C73','#35534C','#AFD6BA'),'D':('#877D61','#4A554B','#293F37','#C5A467')};skin,hair,coat,trim=colors[fam]
 kinds={1:'blade',2:'sling'if fam=='G'else'spear'if fam=='Wf'else'lantern',3:'tower',4:'spear',5:'bomb'if fam=='G'else'dual'if fam=='Wf'else'lantern'if fam=='P'else'axe',6:'spear'if fam=='G'else'candle'if fam=='Wf'else'scythe'if fam=='P'else'runestaff',7:'pick'if fam=='G'else'dual'if fam=='Wf'else'candle'if fam=='P'else'spear'}
 h=dict(g='f'if eid=='P7'else'm',age=48,height=180,body='giant'if n==7 else'broad'if n in(3,5)else'dwarf'if fam=='G'else'thin',race='wolf'if fam=='Wf'else'elf'if fam=='G'else'human',skin=skin,hair=hair,coat=coat,trim=trim,glow='#C5DBA2'if fam!='D'else'#D7B976',weapon=kinds[n],hand='L'if n in(3,5)else'R',hairdo='fur'if fam=='Wf'else'bob'if fam=='P'else'short',eye='#CEBD83',robe=fam=='P'or fam=='D'and n in(2,6),armor=n in(3,5,7),enemy=True)
 if eid=='P4':
  q=Painter((96,128));t=f/COLS[state];flap=math.sin(t*math.tau)*9;q.ellipse((26,111,71,117),'#10232160');q.poly([(36,59),(48,51),(61,62),(66,82),(55,94),(41,91),(32,76)],'#37574F');q.poly([(41,60),(50,57),(56,66),(52,78),(40,74)],'#769B85');q.poly([(39,57),(35,46),(43,38),(56,40),(62,49),(56,61)],'#638973');q.poly([(36,48),(25,54),(38,55)],'#B4C09B');q.rect((40,46,43,48),'#DFE5AD')
  for sg in(-1,1):
   for j in range(5):
    q.poly([(48+sg*5,66+j*2),(48+sg*(22+j*4),41+j*5-flap),(48+sg*(30+j*3),49+j*6-flap),(48+sg*10,86+j)],mix('#385B51','#A1BC96',j*.11))
  for j in range(3):
   xx=42+j*7;q.poly([(xx,87),(xx+4,87),(xx+6,108),(xx+1,111),(xx-2,103)],'#A3BE9B');q.rune(xx+2,100,'#466851',.7)
  return q.im
 im,layers=figure(eid,state,f,direction,override=h);p=Painter((96,128));p.im=im;p.d=ImageDraw.Draw(p.im);hy=26 if n==7 else 43 if fam=='G'and n not in(3,5)else 31
 if fam=='D':
  for sg in(-1,1):p.poly([(47+sg*8,hy-4),(47+sg*14,hy-14),(47+sg*11,hy-21),(47+sg*7,hy-11)],trim);p.line([(47+sg*9,hy-6),(47+sg*12,hy-13)],'#D6C497')
 if fam=='P':
  p.poly([(32,hy+7),(33,hy-8),(44,hy-15),(57,hy-9),(63,hy+9),(55,hy+3),(51,hy-3),(42,hy-3),(38,hy+8)],coat);p.line([(35,hy-6),(44,hy-12),(56,hy-7)],shade(coat,1.5),2)
  if n==5:
   p.poly([(38,hy+2),(56,hy+2),(55,hy+15),(47,hy+19),(39,hy+13)],'#AEBFAA');p.line([(41,hy+7),(45,hy+7)],'#38564B');p.line([(50,hy+7),(54,hy+7)],'#38564B')
 if fam=='G'and n==6:
  p.line([(14,113),(14,15)],'#A99160',3);p.poly([(15,16),(39,18),(35,29),(39,38),(16,37)],'#976B47');p.rune(25,26,'#D5BF88',1.5)
 if n==7:
  for x,yy in[(35,hy-12),(43,hy-20),(52,hy-18),(60,hy-10)]:p.poly([(x-2,hy-3),(x-3,yy),(x+1,yy-2),(x+3,hy-3)],trim)
 if fam=='G':
  # Goblin face has a broad low brow and pointed nose, not the heroes' anime face.
  if direction!=3:
   p.poly([(35,hy+4),(42,hy+2),(49,hy+5),(55,hy+10),(49,hy+13),(40,hy+11)],'#A3AE73');p.poly([(47,hy+6),(56,hy+9),(54,hy+12),(47,hy+11)],'#81955E');p.line([(36,hy+1),(43,hy+2)],'#3B4F36',2);p.line([(50,hy+2),(55,hy+1)],'#3B4F36',2)
  if n==2:
   p.poly([(10,69),(19,65),(24,77),(22,91),(11,94)],'#786949');p.line([(11,72),(22,70)],'#B6A374',2);p.line([(66,78),(77,61),(82,66),(75,76),(66,78)],'#BEAD7C',2);p.ellipse((77,61,83,67),'#929B87',INK)
  if n==5:
   p.poly([(65,61),(80,59),(88,65),(86,91),(71,97),(64,88)],'#8F643D');p.line([(67,67),(85,65)],'#C1A16C',3);p.line([(69,88),(85,86)],'#C1A16C',3);p.line([(80,59),(83,51),(79,46)],'#D7B572',2);p.poly([(78,40),(82,46),(80,51),(76,47)],'#E9BC6D')
 if fam=='P':
  if direction!=3:
   p.poly([(39,hy+2),(54,hy+1),(57,hy+11),(49,hy+18),(39,hy+14)],'#294C43');p.line([(41,hy+6),(45,hy+6)],'#BBD9AB',2);p.line([(51,hy+6),(55,hy+5)],'#BBD9AB',2)
 if fam=='D'and n in(3,5,7):
  for sg in(-1,1):
   p.poly([(47+sg*12,53),(47+sg*16,43),(47+sg*24,47),(47+sg*27,58),(47+sg*18,61)],'#46594F');p.line([(47+sg*16,45),(47+sg*22,49)],'#B7A56E',2)
  p.line([(41,66),(45,71),(42,77),(47,83)],'#B59A59',2)
 if fam=='G'and n==4:
  # Glider is a separate back layer with cross-spars, not extra anatomical wings.
  q=Painter((96,128));q.poly([(4,32),(46,7),(91,32),(49,51)],'#617F4E');q.line([(4,32),(91,32)],trim,2);q.line([(46,7),(49,51)],trim,2);q.im.alpha_composite(p.im);p.im=q.im
 return p.im
def material_bevel(im):
 # Controlled 1px light ramps on authored material boundaries. No randomness or raster scaling.
 src=im.copy();a=src.load();o=im.load();w,h=im.size
 for yy in range(2,h-2):
  for xx in range(2,w-2):
   c=a[xx,yy]
   if c[3]<200 or max(c[:3])<55:continue
   left=a[xx-2,yy];right=a[xx+2,yy];up=a[xx,yy-2]
   if c==left and c!=right and right[3]>100:o[xx,yy]=(*shade(c,.91),c[3])
   elif c!=left and left[3]>100 and c==right:o[xx,yy]=(*mix(c,'#E1E5C7',.16),c[3])
   elif c!=up and up[3]>100 and a[xx,yy+2]==c:o[xx,yy]=(*mix(c,'#E1E5C7',.1),c[3])

def export_hero(cid):
 folder=OUT/'characters'/cid;folder.mkdir(parents=True,exist_ok=True);source=SRC/'characters'/cid;source.mkdir(parents=True,exist_ok=True);records=[];stats=[]
 h=BASE[cid];character=next(x for x in DATA['roster']if x['id']==cid)
 for state,n in COLS.items():
  sheet=Image.new('RGBA',(96*n,128*4));hashes=[];edgeframes=[]
  for di in range(4):
   for f in range(n):
    im,ls=figure(cid,state,f,di);sheet.alpha_composite(im,(96*f,128*di));hashes.append(hashlib.sha256(im.tobytes()).hexdigest());box=im.getbbox()
    if box and(box[0]<=0 or box[2]>=96 or box[1]<=0 or box[3]>=128):edgeframes.append([di,f,list(box)])
  path=folder/f'{state}_sheet.png';sheet.save(path);records.append(dict(state=state,path=str(path.relative_to(ROOT)),cell=[96,128],columns=n,rows=4,fps=6 if state=='idle'else 12 if state in('attack','walk')else 10,pivot=[48,116],directions=['south','west','east','north']))
  stats.append(dict(state=state,frames=n*4,unique_frames=len(set(hashes)),edge_frames=edgeframes))
 im,layers=figure(cid);im.save(folder/'idle.png');im.save(OUT/f'hero_{cid}.png')
 full,lay=figure(cid,portrait=True);clean=Image.new('RGBA',full.size)
 for key,v in lay.items():
  lp=source/'layers';lp.mkdir(exist_ok=True);v.save(lp/f'{key}.png')
  if key!='shadow':clean.alpha_composite(v)
 clean.save(folder/'fullbody.png');(OUT/'portraits').mkdir(exist_ok=True);clean.save(OUT/'portraits'/f'hero_{cid}.png')
 # The UI portrait is a deliberate head-and-torso composition from this independent adult drawing.
 # Never enlarged from a combat sprite; extra expression faces are rendered independently.
 for expression in('neutral','happy','alert','hurt','focus'):
  fullx,_=figure(cid,portrait=True,expression=expression);head_y=112 if h['body']=='dwarf'else 54 if h['body']=='giant'else 66;top=max(0,int(head_y*2-100));crop=fullx.crop((106,top,386,top+320));crop.resize((280,320),Image.Resampling.NEAREST).save(folder/f'face_{expression}.png')
 neutral=Image.open(folder/'face_neutral.png');neutral.save(folder/'portrait.png')
 # Three directions rendered separately preserve anatomical hands and asymmetric equipment.
 for di,name in[(0,'front'),(1,'left'),(3,'back')]:figure(cid,direction=di,portrait=True)[0].save(source/f'reference_{name}.png')
 (folder/'animations.json').write_text(json.dumps(dict(id=cid,name=character['name'],art_version='anime_pixel_v2',animations=records),ensure_ascii=False,indent=2))
 (source/'identity.json').write_text(json.dumps(dict(id=cid,name=character['name'],visual_spec=h,canonical='art_source/references/角色立绘与服设详细设定.md',generator='tools/generate_art_v2.py',portrait_source='512x768 separately posed pixel drawing; two-pixel authored grid',sprite_source='96x128 independent articulated drawing',shadows='layers/shadow.png',not_image_generated=True),ensure_ascii=False,indent=2))
 (source/'palette.json').write_text(json.dumps({key:value for key,value in h.items()if isinstance(value,str)and value.startswith('#')},indent=2))
 canonical=(ROOT/'art_source/references/角色立绘与服设详细设定.md').read_text();brief=re.search(r'^### '+re.escape(cid)+r' .*?(?=^### |^## |\Z)',canonical,re.M|re.S)
 if brief:(source/'character_brief.md').write_text(brief.group(0).strip()+'\n')
 (source/'README.md').write_text(f"# {cid} {character['name']}\n\nAuthoritative visual brief: ../../../references/角色立绘与服设详细设定.md. Identity, palette, handedness and anatomy are recorded in identity.json. Layers are genuine transparent PNG components: back (hair/wings/tail/cape), body/garments, head/hair, equipment, local light and independent shadow. Rebuild with tools/generate_art_v2.py --heroes {cid}.\n\nThe portrait uses its own 512×768 canvas and adult skeleton proportions. Combat sprites are separately drawn96×128 with floor pivot48,116, not reduced portraits. Editing named geometry and palettes in the Python source preserves all generated views. No external model or image-generation service was used. This is a procedural demo art revision and does not claim hand-painted final-production quality.\n")
 return stats

def export_enemy(eid):
 folder=OUT/'enemies'/eid;folder.mkdir(parents=True,exist_ok=True);stats=[];records=[]
 for state,n in COLS.items():
  if state=='skill':continue
  sheet=Image.new('RGBA',(96*n,128*4));hashes=[];edges=[]
  for di in range(4):
   for f in range(n):
    im=enemy_v2(eid,state,f,di);sheet.alpha_composite(im,(f*96,di*128));hashes.append(hashlib.sha256(im.tobytes()).hexdigest());box=im.getbbox()
    if box and(box[0]<=0 or box[2]>=96 or box[1]<=0 or box[3]>=128):edges.append([di,f,list(box)])
  path=folder/f'{state}_sheet.png';sheet.save(path);records.append(dict(state=state,path=str(path.relative_to(ROOT)),columns=n,rows=4,cell=[96,128],pivot=[48,116],directions=['south','west','east','north'],fps=6 if state=='idle'else 12 if state in('attack','walk')else 10));stats.append(dict(state=state,frames=n*4,unique_frames=len(set(hashes)),edge_frames=edges))
 idle=enemy_v2(eid);idle.save(folder/'idle.png');idle.save(OUT/f'enemy_{eid}.png');(folder/'animations.json').write_text(json.dumps(dict(id=eid,art_version='anime_pixel_v2',animations=records),indent=2));return stats

def make_previews():
 ids=[x['id']for x in DATA['roster']];preview=Image.new('RGBA',(9*128,2*176),'#263E35');d=ImageDraw.Draw(preview)
 for i,cid in enumerate(ids):
  path=OUT/'characters'/cid/'idle.png'
  if path.exists():preview.alpha_composite(Image.open(path),(i%9*128+16,i//9*176+12));d.text((i%9*128+56,i//9*176+148),cid,fill='#E5E8CB')
 preview.save(SRC/'heroes-overview.png')
 por=Image.new('RGBA',(6*256,3*384),'#263E35');d=ImageDraw.Draw(por)
 for i,cid in enumerate(ids):
  path=OUT/'characters'/cid/'fullbody.png'
  if path.exists():im=Image.open(path);im.thumbnail((256,364),Image.Resampling.NEAREST);por.alpha_composite(im,(i%6*256,i//6*384));d.text((i%6*256+122,i//6*384+368),cid,fill='#E5E8CB')
 por.save(SRC/'portraits-overview.png')
 ep=Image.new('RGBA',(9*112,4*152),'#263E35');d=ImageDraw.Draw(ep)
 for i,e in enumerate(DATA['enemies']):
  path=OUT/'enemies'/e['id']/'idle.png'
  if path.exists():ep.alpha_composite(Image.open(path),(i%9*112+8,i//9*152));d.text((i%9*112+45,i//9*152+132),e['id'],fill='#E5E8CB')
 ep.save(SRC/'enemies-overview.png')
 for cid in('A1','F1','D1','W1','H1','S1'):
  p=OUT/'characters'/cid/'attack_sheet.png'
  if p.exists():
   sheet=Image.open(p);contact=Image.new('RGBA',(8*96,2*152),'#263E35');d=ImageDraw.Draw(contact)
   for j in range(16):contact.alpha_composite(sheet.crop((j*96,0,(j+1)*96,128)),(j%8*96,j//8*152));d.text((j%8*96+40,j//8*152+132),str(j),fill='#E5E8CB')
   contact.save(SRC/f'{cid}-attack-contact.png')

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--heroes',nargs='*');ap.add_argument('--enemies',action='store_true');ap.add_argument('--all',action='store_true');a=ap.parse_args();qa={}
 ids=list(BASE)if a.all or a.heroes is None and not a.enemies else a.heroes or[]
 for cid in ids:qa['hero.'+cid]=export_hero(cid);print('hero',cid,flush=True)
 if a.all or a.enemies:
  for e in DATA['enemies']:qa['enemy.'+e['id']]=export_enemy(e['id']);print('enemy',e['id'],flush=True)
 make_previews()
 from audit_art_v2 import audit
 delivery=audit(ROOT)
 print('PNG assets',delivery['png_assets'],'QA edge-touch frames',delivery['edge_touch_frames'],'errors',len(delivery['errors']))
