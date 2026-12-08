"""Artifact QA for the three simulation-owned Blender maps and English content.
Run with Python 3; Pillow is optional and enables the contact sheet.
"""
import json, re, struct, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'art_source/blender/sim'
MAPS=['cave','grave','rift']
report={'maps':{},'translation':{}}
for mapid in MAPS:
    png=ROOT/'assets/hd/maps'/mapid/'background.png'
    raw=png.read_bytes(); assert raw[:8]==b'\x89PNG\r\n\x1a\n'
    width,height,depth,color=struct.unpack('>IIBB',raw[16:26])
    assert (width,height,depth,color)==(960,550,8,6),(png,width,height,depth,color)
    camera=json.loads((SOURCE/(mapid+'_validation.json')).read_text())
    assert len(camera['high_platforms'])==9
    maximum=max(v['error_px'] for v in camera['camera_validation']); assert maximum<.001
    glb=SOURCE/(mapid+'.glb'); data=glb.read_bytes(); magic,version,length=struct.unpack('<4sII',data[:12]); assert (magic,version,length)==(b'glTF',2,len(data))
    jl,jtype=struct.unpack('<II',data[12:20]); assert jtype==0x4E4F534A
    doc=json.loads(data[20:20+jl]); assert len(doc.get('meshes',[]))>100
    platforms=[n for n in doc['nodes'] if n.get('name','').startswith('Raised deployment top 0.245')]
    assert len(platforms)==9
    blend=SOURCE/(mapid+'.blend'); assert blend.stat().st_size>1000000
    files={str(f.relative_to(ROOT)):{'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in [png,glb,blend]}
    report['maps'][mapid]={'image':[width,height,'RGBA'],'camera_error_px':maximum,'scene_objects':camera['objects'],'glb_meshes':len(doc['meshes']),'high_platform_count':len(platforms),'files':files}
source=json.loads((ROOT/'data/design.json').read_text()); translations=json.loads((ROOT/'data/localization_en.json').read_text()); strings=[]
def scan(value):
    if isinstance(value,str) and re.search('[\u4e00-\u9fff]',value): strings.append(value)
    elif isinstance(value,list):
        for v in value:scan(v)
    elif isinstance(value,dict):
        for v in value.values():scan(v)
scan(source)
missing=sorted(set(strings)-translations.keys()); assert not missing,missing
chinese=[k for k,v in translations.items() if re.search('[\u4e00-\u9fff]',v)]; assert not chinese,chinese
numeric=[]
for s in strings:
    a=sorted(re.findall(r'\d+(?:\.\d+)?',s));b=sorted(re.findall(r'\d+(?:\.\d+)?',translations[s]))
    if a!=b:numeric.append(s)
assert not numeric,numeric
report['translation']={'dictionary_entries':len(translations),'source_occurrences':len(strings),'unique_source_strings':len(set(strings)),'missing':missing,'numeric_mismatches':numeric,'target_chinese':chinese}
(SOURCE/'artifact_qa.json').write_text(json.dumps(report,indent=2)+'\n')
try:
    from PIL import Image,ImageDraw
    contact=Image.new('RGB',(960,3*316+42),(14,22,25)); draw=ImageDraw.Draw(contact)
    for i,mapid in enumerate(MAPS):
        im=Image.open(ROOT/'assets/hd/maps'/mapid/'background.png').convert('RGB');im=im.resize((960,550));im.thumbnail((540,310))
        contact.paste(im,(0,42+i*316)); draw.text((560,70+i*316),mapid.upper(),fill=(210,225,212))
        draw.text((560,94+i*316),'960 x 550 / Cycles CPU / 24 samples',fill=(160,184,176))
        draw.text((560,118+i*316),f"{report['maps'][mapid]['scene_objects']} scene objects / 9 platforms",fill=(160,184,176))
        draw.text((560,142+i*316),'Native .blend + .glb source included',fill=(160,184,176))
    draw.text((18,14),'SYLVARUNE / ORIGINAL BLENDER ENVIRONMENTS',fill=(226,205,143))
    contact.save(SOURCE/'environment_contact.png')
except ImportError:pass
print(json.dumps(report,indent=2))
