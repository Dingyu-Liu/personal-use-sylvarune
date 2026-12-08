#!/usr/bin/env python3
"""Check manuscript preservation and release content completeness without a network request."""
from pathlib import Path
import hashlib,importlib.util,json,re
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('narrative',ROOT/'tools/import_narrative.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
raw=module.make_zh()
audit=json.loads((ROOT/'narrative_source/source-audit.json').read_text())
original=Path('/Users/edy/Desktop/立绘包/我方角色档案与世界剧情_2026-12-04')
for filename,item in audit['files'].items():
    copy=ROOT/'narrative_source/original'/filename
    assert hashlib.sha256(copy.read_bytes()).hexdigest()==item['sha256'],filename
    if original.exists():assert hashlib.sha256((original/filename).read_bytes()).hexdigest()==item['sha256'],filename
locales={}
for language in ['zh','en']:
    path=ROOT/'data'/('lore_'+language+'.json');text=path.read_text();book=json.loads(text)
    assert set(book['characters'])==set(raw['characters'])
    assert len(book['chapters'])==5 and set(book['stages'])==set(raw['stages'])
    assert all(len(v['story'])>500 and len(v['history'])>100 for v in book['characters'].values())
    assert all(v['body'] and v['dialogue'] for v in book['chapters'])
    assert all(v['body'] and v['dialogue'].count('**')>=6 for v in book['stages'].values())
    if language=='en':assert not re.search(r'[\u3400-\u9fff]',text)
    if language=='zh':
        for id in book['characters']:assert book['characters'][id]['story']==raw['characters'][id]['story'], 'Personal story truncated or altered '+id
        assert book['chapters']==raw['chapters'], 'Original chapter text or key dialogue changed'
        assert book['stages']==raw['stages'], 'Original stage outline or dialogue changed'
    locales[language]={'characters':18,'chapters':5,'stages':25,'sha256':hashlib.sha256(text.encode()).hexdigest(),'bytes':len(text.encode()),'full_character_story_characters':sum(len(v['story']) for v in book['characters'].values())}
result={'source_files':len(audit['files']),'original_and_archived_sha256_match':original.exists(),'locales':locales,'chinese_full_personal_stories_chapters_and_stage_records_match_source_import':True,'english_no_CJK':True,'offline_runtime':True,'source_note':'Reader adaptations and translation provenance in NARRATIVE_CONTENT.md'}
(ROOT/'docs/narrative-content-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
