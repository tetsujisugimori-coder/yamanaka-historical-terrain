"""Extract the versionable viewer/report metric subset; raw logs kept separately."""
import argparse
import json
import re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('raw',type=Path);p.add_argument('pose',type=Path);p.add_argument('out',type=Path)
a=p.parse_args()
x=json.loads(a.raw.read_text()); cad=json.loads(a.pose.read_text())
v={k:x[k] for k in ('schema','source','scope','transform','sampling','leaf_metrics','support_sensitivity','survey_context_points','negative_controls')}
v['models']={}
keep=('status','under_min_m','under_max_m','worst_point_web','ground_point_web')
for model,entry in x['models'].items():
 m={k:b for k,b in entry.items() if k!='poses'}
 m['poses']={}
 for name,q in entry['poses'].items():
  m['poses'][name]={k:b for k,b in q.items() if k!='surface'}
  m['poses'][name]['surface']={s:{i:{k:r[k] for k in keep if k in r} for i,r in rr.items()
       if i.endswith(('post','foot','base')) or re.match(r'^[LR]-B0',i) or model=='C'} for s,rr in q['surface'].items()}
 v['models'][model]=m
v['cad']=cad
v['selected_yamanaka_inputs']=x['verified_assets']['yamanaka']
v['upstream_part_hash_counts']={k:len(r) for k,r in x['verified_assets']['castle'].items()}
with a.out.open('x',encoding='utf-8') as f:
 json.dump(v,f,separators=(',',':'),ensure_ascii=False)
 f.write('\n')
