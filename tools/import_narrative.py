#!/usr/bin/env python3
"""Import the supplied manuscript and build offline bilingual reading data.

English drafts use Google's public translation endpoint, then a local editorial
override file. Network access is needed only when rebuilding an uncached draft.
The game itself reads bundled JSON and never contacts a translation service.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib, json, re, time, urllib.parse, urllib.request

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'narrative_source/original'
CACHE=ROOT/'narrative_source/translation-cache'
NAMES={'岚翎':'Gale','烬弦':'Cinder','霜哨':'Frost','绯榛':'Ember','伊澜':'Rain','赫兹':'Volt','柏盾':'Flint','洛桑':'Aegis','格罗':'Cairn','芬牙':'Fang','焰斧':'Forge','瑟芙':'Kestrel','艾露':'Willow','芙铃':'Clover','奥林':'Beacon','绮萝':'Chime','莫苔':'Rowan','维娅':'Astra'}
TERMS={'希尔瓦之心':'the Heart of Sylva','根誓同盟':'the Rootbound Alliance','格鲁姆·掘王':'Grum, the Delver King','沼冠·千滴之母':'Marshcrown, Mother of a Thousand Drops','芬里克·蚀月王':'Fenrik, the Eclipse King','莫尔维娜·墓园女王':'Morvina, the Cemetery Queen','维萨隆·黯根魔王':'Vessalon, the Duskroot Demon King','维萨隆':'Vessalon','莫尔维娜':'Morvina','芬里克':'Fenrik','格鲁姆':'Grum','千滴之母':'the Mother of a Thousand Drops','岩根符文':'the Stone Root Rune','雨根符文':'the Rain Root Rune','风根符文':'the Wind Root Rune','魂根符文':'the Soul Root Rune','星根符文':'the Star Root Rune','岩根':'Stone Root','雨根':'Rain Root','风根':'Wind Root','魂根':'Soul Root','星根':'Star Root','魔瘴':'the miasma','魔晶':'blight crystal','哀歌石碑':'Lament Totem','黯根王座':'the Duskroot Throne'}
TERMS.update(NAMES)

# New short exchanges bridge the supplied per-stage outlines. They do not
# trigger recruitment, change a squad, or assume the speaker was deployed.
STAGE_LINES=[
 [('Lumi','矿道口还有人在等。先把回来的路守住。'),('柏盾','我认得押运标记。工人的撤离道在军路旁边。'),('芬牙','别追进岔道；守住这里，他们才有路回来。')],
 [('岚翎','两处岔道都收到了同一批矿晶，我把回报放在一起。'),('艾露','症状相似，接触时间却不同。再取一份水样。'),('柏盾','粉尘进了水槽。不能只找一个矿工顶罪。')],
 [('烬弦','种库的焦根也有这样的光。把它和矿样放在一起看。'),('岚翎','空中的风筝也在护送外运线。证物不能丢。'),('烬弦','我会控制火线。该留下的树根，不会一并烧掉。')],
 [('柏盾','旗后的不是全是矿军。废道里还有普通工人。'),('焰斧','外围的盾带修好了。撤离的人先走，工具我来搬。'),('Lumi','深井在借岩根的力量继续采掘。我们得走到源头。')],
 [('柏盾','停工以后怎样生活，我们会记下；继续让人站在塌方下，不是答案。'),('岚翎','震矿预警到了。按约好的路线接替！'),('Lumi','守住这个空隙，我来辨认符文的回应。')],
 [('绮萝','传言说病是跟着药师来的。可最早的药单，比她到得还早。'),('芙铃','你们可以查我的记录。先别让病人继续喝同一处水。'),('艾露','药材和水样分开带，干燥的路留给担架。')],
 [('伊澜','我带出了能走的人，后面还有被酸液封住的路。'),('艾露','先接到干燥处。你的雨量记录也请留下。'),('伊澜','这一次，我们不等预言来决定谁能撤离。')],
 [('伊澜','这份水样的变化，和下游发病的时间对上了。'),('芙铃','药能缓解，不代表水源已经好了。'),('Lumi','几股水都在往冠状水体汇集。我们再往前确认。')],
 [('洛桑','我护送的人来自墓园。先让两边的担架放下。'),('柏盾','你守住干路，我来接这边的重压。'),('洛桑','轮换的信号先说清楚，别让谁独自守到底。')],
 [('伊澜','藤根冠正在收紧，回流全被它拉住了。'),('芙铃','分开站。泥雨落过的地方，先别去取水。'),('Lumi','先挡住浮泡，等它失去控制汇流的力量。')],
 [('芬牙','路形没变，可刻痕有人改过。别把失联当成背叛。'),('莫苔〔书写〕','这里有被覆盖的根纹。请给我核对的时间。'),('Lumi','先点亮灯柱，我们只按能确认的路行动。')],
 [('霜哨','两条退路都量过了，光圈外的距离仍要复核。'),('芬牙','我带回现场的回报，你来补上标记。'),('岚翎','两路的消息都送到同一个地方，别让一边独自猜。')],
 [('瑟芙','从空中看，树冠连在一起；地面的人却过不去。'),('岚翎','夜翼绕过了阻挡。对空和路口都得有人照看。'),('瑟芙','这段我和地面队伍一起走，再确认一次退路。')],
 [('格罗','先止住正在伤人的瘴狼，也给清醒的人留一条路。'),('艾露','安全的位置已经划好了，伤者带到盾后。'),('莫苔〔书写〕','控制纹样还在往深处延伸。墓园一侧需要继续核查。')],
 [('格罗','族群不能只剩下服从猎夜这一条选择。'),('霜哨','灯下的距离重新确认。月裂预警时，按退路轮换。'),('Lumi','风根还在回应。击败源头，才能让这段联系松开。')],
 [('洛桑','那是旧守门的步子。熟悉，不等于已经清醒。'),('奥林','先把活人的救护位置保住，我把守夜记录交给你们。'),('Lumi','关闭哀歌石碑。不要让伤者一直留在受抑的位置。')],
 [('赫兹','两岸的灯不能全靠一个人值守。先确认导流，再交班。'),('焰斧','承力扣我检查过了，使用的位置也再试一次。'),('Lumi','契约沿节点传递，我们可以逐段核查它的方向。')],
 [('洛桑','它还记得敲门，却没有停下攻击。盾先别放下。'),('莫苔〔书写〕','魂卫身上的记号，和墓册边缘属于同一组。'),('奥林','源头不在这具铠甲里。给调查的人留住通路。')],
 [('奥林','封声时也别慌。换药、接替和撤离的信号还在。'),('洛桑','守夜记录我来接，你先让后方的人完成交班。'),('Lumi','这层契约接到了魔界。我们得找到更上面的指令。')],
 [('奥林','我愿意记住名字，却不愿让他们被反复叫回来服役。'),('洛桑','追魂烛要落下了。照原来的信号撤到治疗位置。'),('Lumi','魂根就在她维持的契约里。守住回收的时间。')],
 [('Lumi','四枚符文已经归位，可改造过的通路，我还读不全。'),('岚翎','旧图只是一份待核验的回报。我把不同位置的消息带回来。'),('洛桑','压住这一轮脉冲，也要为下一轮留接替的人。')],
 [('维娅','这些通道有我的署名。我不会把责任只推给使用地图的人。'),('洛桑','原图保留，安全的路逐段验证。'),('莫苔〔书写〕','有改建，也有缺项。我们把没有确认的地方标出来。')],
 [('维娅','星根是校准连接的节点，不能只把它当作力量来源。'),('莫苔〔书写〕','古树一侧的符纹与这段刻度吻合。下一处还需现场互校。'),('Lumi','通道已经确认了一段。先稳住防线，再继续向王座推进。')],
 [('焰斧','装备都检查过了，别省掉最后一次试扣。'),('艾露','治疗和接替的位置记清楚，不能把谁留在火环里。'),('维娅','退路已修正。没有需要牺牲某一族群的捷径。')],
 [('维娅','不同的回报可以互相核对，王座不该替所有人决定。'),('柏盾','需要接替就说，我们不是靠一个人撑到底。'),('Lumi','等星根归位，按核对好的顺序重新接上各处回应。')],
]

def sections(text,level=2):
    pattern=r'^'+('#'*level)+r' (.+)\n'
    matches=list(re.finditer(pattern,text,re.M))
    return [(m[1].strip(),text[m.end():matches[i+1].start() if i+1<len(matches) else len(text)].strip()) for i,m in enumerate(matches)]

def clean(text):
    text=re.sub(r'【(?:既有与扩写|既有|扩写|本篇)】','',text)
    lines=[]
    for line in text.splitlines():
        if line.startswith('|'):
            cells=[x.strip() for x in line.strip('|').split('|')]
            if not cells or cells[0] in ['项目','符文'] or all(re.fullmatch(r'[-: ]*',x) for x in cells):continue
            line=' · '.join(cells) if len(cells)>2 else '**'+cells[0]+'**：'+cells[1]
        lines.append(line)
    return '\n'.join(lines).strip()

def make_zh():
    data={'version':1,'language':'zh','characters':{},'chapters':[],'stages':{}}
    hashes={}
    for f in sorted(SOURCE.rglob('*.md')):
        text=f.read_text();hashes[str(f.relative_to(SOURCE))]={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'characters':len(text)}
    for folder in sorted(x for x in SOURCE.iterdir() if x.is_dir() and x.name!='世界观与主线剧情'):
        code=folder.name.split('_')[0]
        files={i:next(folder.glob(code+'_'+str(i).zfill(2)+'_*.md')).read_text() for i in range(1,5)}
        id=re.search(r'\| 角色编号 \| ([A-Z]\d) \|',files[1])[1]
        name=folder.name.split('_',1)[1]
        full_en=files[1].splitlines()[0].split(' / ')[1].rsplit(' · ',1)[0]
        intro=dict(sections(files[2].split('\n---')[0]))
        profile=files[1].split('\n---')[0];profile=profile[profile.index('## 基础档案'):]
        history=files[3][files[3].index('1. '):]
        history=re.sub(r'这是可部署角色.*?时间。\n?','',history)
        history=history.replace('故事解决一次具体选择，后续仍需通过同伴协作与实际行动继续成长。','')
        story=files[4].split('\n---\n',1)[1].strip()
        story_title=re.search(r'《(.+?)》',files[4])[1]
        timing=re.search(r'\*\*故事时间\*\*：(.+)',files[4])[1]
        data['characters'][id]={'code':code,'name':name,'full_name':full_en,'tagline':intro['角色卡短句'],'biography':clean(intro['图鉴简介']),'profile':clean(profile),'history':clean(history),'story':clean(story),'story_title':story_title,'timing':timing,'gallery':'res://assets/delivered/characters/'+id+'/gallery.png'}
    world=SOURCE/'世界观与主线剧情'
    data['worldview']=clean((world/'01_底层世界观.md').read_text().split('## 世界的起点\n',1)[1])
    data['worldview']='## 世界的起点\n\n'+data['worldview']
    main=sections((world/'03_主线故事正文.md').read_text())
    data['prologue']={'title':main[0][0],'body':clean(main[0][1])}
    data['epilogue']={'title':main[-1][0],'body':clean(main[-1][1])}
    data['synopsis']='五枚根之符文被夺走后，希尔瓦之心的根脉逐渐受侵蚀。Lumi与最初六名守林者组成根誓同盟，从矿道的一封求援出发，沿污染的水脉、失联的哨林与受缚的亡者，追查通向魔界王座的控制网络。\n\n每章解决当地的危机，也带回下一步能够核查的证据。夺回岩、雨、风、魂、星五枚符文后，同盟重新校准各处联系，封闭裂隙。森林的恢复仍需要清理、救治、寻找失踪者和各族共同重建。\n\n这里的角色档案、章节与关卡故事全部开放阅读；正式出战仍由玩家自由编队。'
    timeline=(world/'05_时间线与设定一致性.md').read_text()
    data['timeline']=clean(timeline[timeline.index('## 全局时间线'):timeline.index('## 个人故事放置原则')])
    dialogue_sections=sections((world/'04_关键对白与入队短剧情.md').read_text())
    recruits={}
    for title,body in sections(dict(dialogue_sections)['十二位后续角色入队短剧情'],3):
        recruits[title.split(' ')[0]]=clean(re.sub(r'^系统触发参考：.*?\n\n','',body))
    stage_parts=sections((world/'02_五章主线与25关衔接.md').read_text())[:25]
    recruit_stages={'1-3':['A2'],'1-5':['W2'],'2-2':['F2'],'2-4':['D2'],'2-5':['H2'],'3-2':['A3'],'3-4':['D3','S2'],'3-5':['W3'],'4-2':['F3'],'4-4':['H3'],'5-3':['S3']}
    for i,(title,body) in enumerate(main[1:-1]):
        parts=dict(sections(dialogue_sections[i][1],3))
        chapter={'number':i+1,'title':title,'body':clean(body),'dialogue':clean(dialogue_sections[i][1]),'map_id':['cave','marsh','forest','grave','rift'][i]}
        data['chapters'].append(chapter)
        for j in range(5):
            idx=i*5+j;stage_title,stage_body=stage_parts[idx];id=stage_title.split(' ')[0]
            dialogue='## 战前对话\n\n'+'\n\n'.join('**'+name+'**：“'+line+'”' for name,line in STAGE_LINES[idx])
            if j==0:dialogue+='\n\n## 章首对白\n\n'+parts['章首']
            if j==4:dialogue+='\n\n## 首领前\n\n'+parts['Boss前']+'\n\n## 章末对白\n\n'+parts['章末']
            for recruit in recruit_stages.get(id,[]):dialogue+='\n\n## 同行者的约定 · '+data['characters'][recruit]['code']+'\n\n'+recruits[recruit]
            data['stages'][id]={'title':stage_title,'body':clean(stage_body),'dialogue':clean(dialogue),'chapter':i+1}
    assert len(hashes)==78 and len(data['characters'])==18 and len(data['stages'])==25 and len(data['chapters'])==5
    (ROOT/'narrative_source/source-audit.json').write_text(json.dumps({'source':'User supplied manuscript, 2026-12-04','files':hashes,'new_dialogue':'tools/import_narrative.py STAGE_LINES; derived from the supplied per-stage outlines'},ensure_ascii=False,indent=2)+'\n')
    return data

def translate(text):
    if not re.search(r'[\u3400-\u9fff]',text):return text
    key=hashlib.sha256(('glossary-v1\0'+text).encode()).hexdigest()
    cache=CACHE/(key+'.json')
    if cache.exists():return json.loads(cache.read_text())['english']
    prepared=text
    for a,b in sorted(TERMS.items(),key=lambda kv:-len(kv[0])):prepared=prepared.replace(a,' '+b+' ')
    prepared=re.sub(' +',' ',prepared)
    # Split only at paragraph boundaries so complete prose paragraphs survive.
    chunks=[];current=''
    for para in prepared.split('\n\n'):
        if current and len(current)+len(para)>1250:chunks.append(current);current=''
        current+=('\n\n' if current else '')+para
    if current:chunks.append(current)
    output=[]
    for chunk in chunks:
        url='https://translate.googleapis.com/translate_a/single?'+urllib.parse.urlencode({'client':'gtx','sl':'zh-CN','tl':'en','dt':'t','q':chunk})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url,timeout=25) as r:reply=json.load(r)
                translated=''.join(item[0] for item in reply[0] if item[0])
                if re.search(r'[\u3400-\u9fff]',translated):raise ValueError('Untranslated CJK in reply')
                output.append(translated);break
            except Exception:
                if attempt==3:raise
                time.sleep(1+attempt*2)
    english='\n\n'.join(output)
    cache.write_text(json.dumps({'source':text,'english':english},ensure_ascii=False,indent=2)+'\n')
    return english

def main():
    CACHE.mkdir(parents=True,exist_ok=True)
    zh=make_zh()
    def apply_overrides(book, filename):
        source=ROOT/'narrative_source'/filename
        if not source.exists():return
        for path,text in json.loads(source.read_text()).items():
            target=book
            keys=path.split('/')
            for key in keys[:-1]:target=target[int(key)] if isinstance(target,list) else target[key]
            key=keys[-1];target[int(key) if isinstance(target,list) else key]=text
    apply_overrides(zh,'chinese-editorial-overrides.json')
    (ROOT/'data/lore_zh.json').write_text(json.dumps(zh,ensure_ascii=False,indent=2)+'\n')
    en=json.loads(json.dumps(zh));en['language']='en'
    # Reviewed release fields are authoritative; rebuilding them is offline.
    apply_overrides(en,'english-editorial-overrides.json')
    jobs=[]
    def walk(value,path=()):
        if isinstance(value,dict):
            for k,v in value.items():
                if k=='name' and path and path[0]=='characters':value[k]=value['code'];continue
                walk(v,path+(k,))
        elif isinstance(value,list):
            for i,v in enumerate(value):walk(v,path+(i,))
        elif isinstance(value,str) and re.search(r'[\u3400-\u9fff]',value):jobs.append((path,value))
    walk(en)
    def assign(path,text):
        target=en
        for key in path[:-1]:target=target[key]
        target[path[-1]]=text
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(translate,text):path for path,text in jobs}
        for n,future in enumerate(as_completed(futures),1):
            path=futures[future];assign(path,future.result())
            if n%15==0:print('Translated',n,'/',len(jobs),flush=True)
    overrides=ROOT/'narrative_source/english-editorial-overrides.json'
    if overrides.exists():
        for path,text in json.loads(overrides.read_text()).items():assign(tuple(int(x) if x.isdigit() else x for x in path.split('/')),text)
    (ROOT/'data/lore_en.json').write_text(json.dumps(en,ensure_ascii=False,indent=2)+'\n')
    print('Wrote complete bilingual lore:',len(jobs),'translated fields; 18 characters, 5 chapters, 25 stages.',flush=True)

if __name__=='__main__':main()
