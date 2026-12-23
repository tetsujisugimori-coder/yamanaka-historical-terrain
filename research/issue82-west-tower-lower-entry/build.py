"""Produce B with an adjustable site-only stone landing against frozen YAM-009 #88.
No W16/W17 walls, door or stair/ladder part is installed. FCStd is mm / ENH; GLB uses m / E,H,-N.
"""
import hashlib, itertools, json, math, sys
from collections import Counter
from pathlib import Path
import FreeCAD as App, Part
import numpy as np
src,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
locks={'scene.json':'45106cbbaaef44552c7c778ba7ab2bc5de6f542b1309570aae9c2fa45fe9c859','tower-route-contact.FCStd':'60352533de3fd6c93363e7749fc41cbfdd11e7f5f067c8438b3aa1960fe8beb5','tower-route-contact.step':'adc6342939266d682d4870abee1e67cc1decff9cdc4a208731de4d40909593d5'}
for k,v in locks.items():assert sha(src/k)==v,k
s=json.loads((src/'scene.json').read_text());datum=s['datum_m']; terrain=s['terrain_full']; dz=np.array(terrain['z']).reshape(terrain['shape'])
def h(e,n):
 u=(e-terrain['x0'])/terrain['spacing']; v=(n-terrain['y0'])/terrain['spacing']
 i=int(math.floor(u));j=int(math.floor(v)); frac=u-i; f=v-j
 a,b,c,d=dz[j,i],dz[j,i+1],dz[j+1,i],dz[j+1,i+1]
 z=(a+(b-a)*frac+(d-b)*f) if frac>=f else (a+(d-c)*frac+(c-a)*f)
 return z+datum
prior=App.openDocument(str(src/'tower-route-contact.FCStd'))
old={o.Name:o.Shape.copy() for o in prior.Objects if o.TypeId=='Part::Feature'}
App.closeDocument(prior.Name)
assert len(old)==103
meta={p['name']:p['group'] for p in s['parts']}; used={k:v for k,v in old.items() if meta[k] in ('Existing39','SuppliedRoof23','PriorSiteSupports')}
assert len(used)==68
ec,n0,n1,w=-131.,5.11,5.86,.8
threshold=old['Post_SW'].BoundBox.ZMin/1000+datum
natural=h(ec,n1)
a=h(ec,n0)
assert abs(threshold-553.1284008789063)<1e-9
assert .04 < threshold-natural < .08, (threshold, natural)
assert abs(h(ec-w/2,n0)-h(ec+w/2,n0))<1e-8
def V(e,n,z):return App.Vector(e*1000,n*1000,(z-datum)*1000)
# A removable single site stone, top graded outward; very shallow intentional embed.
# For exact frozen TIN at this footprint use a partition on each grid line.
ns=sorted(set([n0,n1]+[x for x in (5.25,5.5,5.75) if n0<x<n1]))
outline=[V(ec-w/2,n,h(ec,n)-.012) for n in ns]+[V(ec-w/2,n1,threshold),V(ec-w/2,n0,a)]
f=Part.Face(Part.makePolygon(outline+[outline[0]]))
landing=f.extrude(App.Vector(1000*w,0,0)).removeSplitter()
assert landing.isValid() and len(landing.Solids)==1
parts={**used,'LowerEntryLanding':landing}
positive=[]
for (ka,aa),(kb,bb) in itertools.combinations(parts.items(),2):
 if not aa.BoundBox.intersect(bb.BoundBox):continue
 vol=aa.common(bb).Volume
 if vol>1e-4:positive.append((ka,kb,vol))
assert not positive, positive
# A nominal generic CAD opening reservation, not future W16 door mesh or identity.
# 840x1900 is from draft W16 S_1_L1, south exterior center, referenced via P0 plan.
gauge=Part.makeBox(840,650,1900,V(ec-.42,n1,threshold))
probe=lambda s:{k:v.common(s).Volume for k,v in parts.items() if v.BoundBox.intersect(s.BoundBox) and v.common(s).Volume>1e-4}
assert not probe(gauge)
shift=gauge.copy();shift.translate(App.Vector(1020,0,0))
assert probe(shift),'overlapping post negative should fail'
assert h(ec,n0)==a and threshold>natural
# The route B reuses approach through N=-0.35 and colors an extension on terrain, never a floating tint mesh.
road=[tuple(x) for x in s['route_m']]
for n in np.linspace(road[-1][1],n0,24)[1:]:
 e=ec; z=h(e,float(n)); road.append((e,float(n),z,road[-1][3]+float(n)-road[-1][1]))
road.append((ec,n1,threshold,road[-1][3]+n1-road[-1][1]))
seam=road[-25]
assert abs(h(seam[0],seam[1])-seam[2])<.00001
# Freeze existing terrain (exact list preserved); width 1.2m approach, landing width 0.8m.
clear=[]
for e in [ec-w/2,ec,ec+w/2]:
 for n in np.linspace(n0,n1,121):
  floor=h(e,float(n)); top=a+(threshold-a)*(n-n0)/(n1-n0)
  bottom=h(ec,float(n))-.012
  clear.append([float(floor-bottom),float(top-floor)])
assert min(x[0] for x in clear)>.01199 and min(x[1] for x in clear)>-1e-7
def sig(q):
 b=q.BoundBox
 return tuple(round(float(x),5) for x in [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax,q.Volume/1e6])
doc=App.newDocument('LowerEntryB')
objs=[]
for k,v in parts.items():
 o=doc.addObject('Part::Feature',k);o.Shape=v;objs.append(o)
doc.recompute();doc.saveAs(str(out/'tower-lower-entry.FCStd'));Part.export(objs,str(out/'tower-lower-entry.step'));App.closeDocument(doc.Name)
p=App.openDocument(str(out/'tower-lower-entry.FCStd'))
st=Part.read(str(out/'tower-lower-entry.step'))
assert Counter(sig(o.Shape) for o in p.Objects)==Counter(sig(o) for o in st.Solids)==Counter(sig(o) for o in parts.values())
assert all(o.isValid() for o in st.Solids)
App.closeDocument(p.Name)
pv,tr=landing.tessellate(.6)
s['parts_B']=[*filter(lambda m:m['name'] in used,s['parts']),dict(name='LowerEntryLanding',group='EntryStone',points_m=[[q/1000 for q in v] for v in pv],triangles=tr)]
s['route_B']=road
# Draw informational route from lower entry inward only and a dashed elevation-change callout
# STOP below floor; no penetrated floor, ladder/steps, or practical path is represented.
s['waiting_hint_m']=[[ec,n1,threshold],[ec,6.65,threshold],[ec,6.65,threshold+2.5]]
s['input_identity']={'head':'53cc3c7107e24f99dbdb76762635b773db7988ae','tree':'471c84a37b71ca6f178626961bdca0490779564d','parent':'de97ab4ad99ffda44a3303438a26b65980611ccf','asset_sha256':locks}
(out/'scene.json').write_text(json.dumps(s,separators=(',',':'))+'\n')
port_report={'pr88':s['input_identity'],'candidate':'B ground entrance reservation only','wave16_17_status':'WAITING_SUPPLY','opening_source':'castle #92 at 707f668db6b286b1c655e2454577aa47fb93338f, unsupplied metadata only','C0_datum_m':datum,
'CAD_A_comparator_solids':len(old),'CAD_B_reuse_solids':len(used),'CAD_B_new_site_only_stone':1,'CAD_B_total_solids':len(parts),'all_pairs_B':len(parts)*(len(parts)-1)//2,'positive_intersection_pairs':positive,
'old_outer_access_only_solids':sorted(set(old)-set(used)), 'lower_approach_path_from_A_fork_m':n1+0.35,'route_B_total_horizontal_m':road[-1][3], 'start_inherited_approach_n_m':-0.35,'start_landing_n_m':n0,'south_threshold_n_m':n1,'threshold_abs_m':threshold,'natural_threshold_abs_m':natural,'natural_threshold_gap_mm':1000*(threshold-natural),'entry_ground_center_e_m':ec,'width_approach_m':1.2,'width_landing_m':w,'height_reservation_m':1.9,'width_reservation_m':.84,'nominal_new_landing_rise_mm':1000*(threshold-a),'nominal_outward_grade_pct':100*(threshold-a)/(n1-n0),'ground_from_fork_to_landing_pct':100*(h(ec,n0)-h(ec,-.35))/(n0+.35),'landing_top_vs_existing_tin_mm':[1000*min(q[1] for q in clear),1000*max(q[1] for q in clear)], 'intentional_stone_embed_mm':12,'new_stone_m3':landing.Volume/1e9,'new_stone_footprint_m2':w*(n1-n0),'terrain_edit_area_m2':0,'cut_m3':0,'fill_m3':0,
'shared_structure_and_roof_geometry_changed':False,'A_external_access_only_timber_m3':sum(v.Volume for k,v in old.items() if meta[k] in ('PriorAccessTreads','StairTimber'))/1e9,'A_external_access_only_stone_m3':sum(v.Volume for k,v in old.items() if meta[k]=='StairStone')/1e9,'B_local_access_timbers_added_m3':0,'B_future_internal_wood':'NOT_ESTIMATED','upper_floor_relative_to_threshold_m':3.3,
'controls':{'shifted_opening_probe_mm3':probe(shift),'part_inventory_mismatch_handled_by_browser':True},'readback':'69 FCStd and STEP corresponding solids','limits':['下階入口は候補座標・予約体積。実測・壁・建具・階段の供給適合ではない。','模型の自然地盤と接地。排水の先、降雨時の挙動、地耐力、滑りは不明。','下部入口までを比較する。内部移動は模式、上階の床板加工なし。']}
(out/'check.json').write_text(json.dumps(port_report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(port_report,ensure_ascii=False,indent=2))
