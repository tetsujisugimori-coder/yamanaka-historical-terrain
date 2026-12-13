#!/usr/bin/env python3
from pathlib import Path
import argparse,base64,json,hashlib
p=argparse.ArgumentParser()
for k in ['prior','bridge','out']:p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--landscape',type=Path)
a=p.parse_args(); here=Path(__file__).resolve().parent
d=json.loads(a.bridge.read_text())
assert d['axes']=='EYS' and str(d['terrainSha256']).startswith('4da1'), 'invalid terrain authority'
assert [c['id'] for c in d['candidates']]==['BR-A','BR-B','BR-C','BR-D'], 'comparison units'
assert [s['id'] for s in d['commonSections']]==['WEST-COMMON','EAST-COMMON']
d['places']=[{'name':'西ノ丸・西木戸口・西櫓','note':'固定15施設と比較導線を保護。西側の個別接続は別資料で確認。'}, {'name':'本丸・二ノ丸・元西櫓','note':'既存の参考景観を継承。回顧史料・公園通路・遺構を区別。'}, {'name':'北ノ丸・三ノ丸・岱崎出丸','note':'新規R12推定Cレイヤーは展示仮説。元地形と従来配置は変更しない。'}]
if a.landscape:
    record=json.loads(a.landscape.read_text())
    d['places'][2:]=[{'name':row['label'],'note':row['purpose']} for row in record['placements']]
data={'candidates':[{k:c[k] for k in ('id','title','parts','metrics','sections') if k in c} for c in d['candidates']],'terrainSha256':d['terrainSha256'],'commonSections':d['commonSections'],'places':d['places']}
img=(a.prior/'previous/r9/shots/R9-chromium-1280-overview.png').read_bytes()
a.out.write_text((here/'exhibit.html').read_text().replace('__IMAGE__',base64.b64encode(img).decode()).replace('__JSON__',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')).replace('__JS__',(here/'exhibit.js').read_text()), encoding='utf-8')
