import csv,json,sys,math
from pathlib import Path
from functools import lru_cache
P=Path(__file__).parent;V=P/'viewer'
sys.path.insert(0,str(P.parent/'workshop-bq'))
from glb_metrics import ground
r=json.loads((V/'features-r6.json').read_text()); bridge=json.loads((V/'bridge-r6.json').read_text())
origin=r['localOriginEN']; rows=[]
work=json.loads((P.parent/'workshop-bq'/'household-data.json').read_text()); base=work['placements']
for a in r['areas']:
 k=a['id'];x,h,z=a['anchor'];g=ground(V/'assets'/a['file'])
 kind,dims,native=[
 ('hall',(11,1.5,8),'居住・詰所の展示仮説'),
 ('store',(7.5,1.5,4.7),'物資の仮置き・貯蔵場面'),
 ('fence',(18,1.6,3),'縁の表示・柵の仮説'),
 ('lookout',(5,1.5,4.5),'駐留の小屋・柵を示す例'),
 ('route',(19,0.3,2),'現道ではない作業場所の仮説'),
 ('wall',(19,1.6,4),'通路と目隠しの展示仮説')][len(rows)]
 # Assign by stable ID, not display order.
 kind,dims,native={i:v for i,v in zip(['honmaru','ninomaru','kitanomaru','motonishi-yagura','sannomaru','daizaki'], [('hall',(11,1.5,8),'居住・詰所の展示仮説'),('store',(7.5,1.5,4.7),'物資の仮置き・貯蔵場面'),('fence',(18,1.6,3),'縁の表示・柵の仮説'),('lookout',(5,1.5,4.5),'見張りのモデル。元西櫓の復元ではない'),('route',(19,.3,2),'短い通路の説明。遺構・現道ではない'),('wall',(19,1.6,4),'柵と木戸口の展示仮説')])}[k]
 w,_,d=dims
 candidates=[]
 for dx in [-7,-5,-3,0,3,5,7]:
  for dz in [-7,-5,-3,0,3,5,7]:
   q=[g(x+dx+w*u,z+dz+d*v) for u in [-.5,-.25,0,.25,.5] for v in [-.5,-.25,0,.25,.5]]
   if None in q: continue
   candidates.append((max(q)-min(q),abs(dx)+abs(dz),dx,dz,min(q),max(q)))
 gap,_,dx,dz,lo,hi=min(candidates)
 rows.append({'id':'y7-'+k,'name':a['name'],'view':'r6-'+k,'sourceAnchorLocal':a['anchor'],'positionLocal':[x+dx,hi+.04,z+dz],'positionEN':[x+dx+origin[0],origin[1]-z-dz],'observationalWindow':a.get('coverageLocalEN',None),'historicalBoundary':None,'crs':'EPSG:6676','unit':'m','source':'三島市案内図・R6 DEM（位置参照のみ）','provenance':'展示仮説・未採用','reason':native,'type':kind,'dimensions':dims,'demGroundRangeM':[lo,hi],'rangeM':gap,'camera':a['camera'],'section':a['file']})
standalone=[
 ('y7-westgate','西木戸口','gate',[-191.5,549.61,36.2],'西側参考C。実測地盤とは別。'),
 ('y7-tower','西櫓','tower',[-131,555.11,-3.9],'R6参考姿勢。新CADの正式供給なし。'),
 ('y7-west','西ノ丸','west',[-16,573,2],'R6観察中心。R7柵は展示仮説。'),
 ('y7-bridge','本丸西堀','bridge-study',bridge['center'],'実測原図での支点未比定。'),
 ('y7-b1','B1階段','stair-study',[-194.2,548,35],'比較展示。名目・実荷重未成立。'),
 ('y7-drain','西側排水','stair-study',[-194.2,548,35],'部分石張りは比較基準。流量・土質・放流点未確定。'),
 ('y7-raoshiba','ラオシバ','',None,'市教委第19次図は北ノ丸北側。調査区は遺構範囲ではない。'),
 ('y7-south','南櫓','',None,'現代整備南櫓と古図名の候補は別。位置は未比定。'),
 ('y7-hojyo','北条丸','',None,'二ノ丸と重複する可能性。案内名とは別管理し、新規曲輪は描かない。')]
for k,n,v,a,note in standalone:
 rows.append(dict(id=k,name=n,view=v,sourceAnchorLocal=a,historicalBoundary=None,crs='EPSG:6676',unit='m',reason=note,provenance='位置参照' if a else '未比定'))
# Lightweight props positioned only in study layer; IDs and coordinates come unchanged from exact workshop package.
props=[]
for k,label in [('honmaru','y7-honmaru'),('ninomaru','y7-ninomaru')]:
 for p in base[k]['objects']:
  name=work['objects'][p['asset']]['light']; dest=V/'assets'/('prop-'+name); dest.write_bytes((P.parent/'workshop-bq/assets'/name).read_bytes())
  props.append(dict(facility=label,file=dest.name,asset=p['asset'],position=p['xyz'],sha256=__import__('hashlib').sha256(dest.read_bytes()).hexdigest()))
j={'version':'R7-study-1','base':'0f521739fb55ba296b0235914c888af8df6cb314','localOriginEN':origin,'crs':'EPSG:6676','unit':'m','facilities':rows,'props':props}
(V/'facilities-r7.json').write_text(json.dumps(j,indent=2,ensure_ascii=False))
with (V/'facilities-r7.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['ID','地点','区分','系','単位','位置E/H/S','注記'])
 w.writerows((v['id'],v['name'],v['provenance'],v['crs'],v['unit'],v.get('positionLocal') or v['sourceAnchorLocal'],v['reason']) for v in rows)
