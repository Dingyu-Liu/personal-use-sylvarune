"""Bake pixel paths and ward stones from the same route coordinates used by Godot."""
from pathlib import Path
import json
import random
from PIL import Image, ImageColor, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'assets/dawn'
PALETTES = {
    'cave': ('443933','766451','a88d6a','d4b389','3a615d','74cba8'),
    'marsh': ('403d25','736439','a18a54','d8b874','4b6650','c3e06f'),
    'forest': ('203739','465452','857e6a','bbaf88','354d6a','83d8f8'),
    'grave': ('2f2c42','56516a','887d8b','bbaab2','514969','c7a7ec'),
    'rift': ('301e28','613534','98533f','dc8b61','593142','ffa964'),
}

def stones(m, stage):
    rng = random.Random(stage)
    dark, shade, base, light, slab, gem = [ImageColor.getrgb('#'+n) for n in PALETTES[m['id']]]
    tiles = set()
    for route in m['routes'].values():
        for (ax,ay),(bx,by) in zip(route,route[1:]):
            assert ax == bx or ay == by
            for x in range(min(ax,bx), max(ax,bx)+1):
                for y in range(min(ay,by),max(ay,by)+1):
                    tiles.add((x,y))
    image = Image.new('RGBA',(960,550))
    mask = Image.new('L',image.size)
    draw = ImageDraw.Draw(mask)
    for x,y in sorted(tiles):
        cx,cy = 30+x*60,45+y*44
        draw.rounded_rectangle((cx-31,cy-23,cx+31,cy+23),9,255)
    shadow = Image.new('RGBA',image.size,(5,12,20,0))
    shadow.putalpha(mask.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(5)).point(lambda a:a*.84))
    image.alpha_composite(shadow,(0,5))
    # Cut the entire road network as a single silhouette so crossings have no seams.
    for size,color in [(7,dark),(3,light),(1,shade)]:
        image.paste(color,(0,0,*image.size),mask.filter(ImageFilter.MaxFilter(size)))
    d = ImageDraw.Draw(image,'RGBA')
    def tone(c,offset):
        return tuple(max(0,min(255,v+offset)) for v in c)
    for x,y in sorted(tiles):
        cx,cy = 30+x*60,45+y*44
        if m['id']=='marsh':
            for j in range(4):
                y0=cy-21+j*11
                d.rounded_rectangle((cx-29,y0,cx+29,y0+9),2,tone(base,rng.randrange(-14,14)))
                d.line((cx-27,y0,cx+27,y0),light)
                for side in (-23,23):
                    d.rectangle((cx+side,y0+4,cx+side+1,y0+5),dark)
                for _ in range(6):
                    u,v=cx+rng.randrange(-26,15),y0+rng.randrange(2,9)
                    d.line((u,v,u+rng.randrange(2,13),v),rng.choice([shade,light]))
        else:
            for j in range(3):
                edges=[-29, rng.randint(-18,0),rng.randint(7,18),29] if j!=1 else [-29,rng.randrange(-6,6),29]
                for a,b in zip(edges,edges[1:]):
                    x0,x1=cx+a,cx+b-1
                    y0,y1=cy-21+j*14,cy-8+j*14
                    c=tone(base,rng.randrange(-12,13))
                    d.rounded_rectangle((x0,y0,x1,y1),3,shade)
                    d.rounded_rectangle((x0+1,y0,x1,y1-2),3,c)
                    d.line((x0+3,y0,x1-3,y0),tone(light,-15))
                    d.line((x0+1,y0+2,x0+1,y1-4),tone(c,20))
                    for _ in range(8):
                        u,v=rng.randint(x0+2,x1-2),rng.randint(y0+2,y1-3)
                        d.line((u,v,u+1,v),tone(c,rng.choice([-19,-12,15])))
                    if rng.random()<.24:
                        d.line([(x0+5,y1-2),(x0+6,y1-5),(x0+4,y1-7),(x0+4,y1-8)],shade)
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            if (x+dx,y+dy) in tiles:continue
            for _ in range(17):
                u=cx+dx*rng.randint(27,34)+dy*rng.randint(-29,29)
                v=cy+dy*rng.randint(20,26)+dx*rng.randint(-20,20)
                d.rectangle((u,v,u+rng.randint(1,5),v+rng.randint(1,3)),rng.choice([dark,shade,slab]))
                if rng.random()<.65:
                    d.line((u,v,u+2,v),rng.choice([base,light,gem]))
    for x,y in m['high']:
        cx,cy=30+x*60,45+y*44
        def octagon(half,depth,lift):
            cut=7
            return [(cx+u,cy+v-lift) for u,v in [(-half+cut,-depth),(half-cut,-depth),(half,-depth+cut),(half,depth-cut),(half-cut,depth),(-half+cut,depth),(-half,depth-cut),(-half,-depth+cut)]]
        d.polygon(octagon(30,21,-2),(6,17,21,215))
        for lift,color in [(1,dark),(3,shade),(5,dark),(8,slab),(10,gem),(11,slab)]:
            d.polygon(octagon(27,18,lift),color)
        for s in [-1,1]:
            d.line((cx+17*s,cy+8,cx+17*s,cy+16),dark,2)
            d.rectangle((cx+16*s,cy+9,cx+16*s+1,cy+11),gem)
        d.polygon(octagon(23,14,11),tone(slab,15),outline=tone(slab,47))
        for _ in range(60):
            u,v=cx+rng.randrange(-20,20),cy+rng.randrange(-22,1)
            d.line((u,v,u+1,v),tone(slab,rng.randint(1,30)))
        for n in [-3,3]:
            d.line([(cx-7,cy-10+n),(cx,cy-14+n),(cx+7,cy-10+n)],gem,2)
    image.save(OUT/(stage+'.webp'),lossless=True,method=4)

if __name__ == '__main__':
    for stage, data in json.loads((ROOT/'data/level_maps.json').read_text()).items():
        stones(data,stage)
    halo=Image.new('RGBA',(128,128))
    for y in range(128):
        for x in range(128):
            r=((x-63.5)**2+(y-63.5)**2)**.5/64
            halo.putpixel((x,y),(255,255,255,round(255*max(0,1-r)**2.4)))
    halo.save(OUT/'glow.png')
