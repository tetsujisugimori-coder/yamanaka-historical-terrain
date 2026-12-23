import os, re, json, hashlib, math, subprocess
from pathlib import Path
from importlib.machinery import SourceFileLoader
import FreeCAD as FC, Part
here=Path(__file__).resolve().parent
repo=here/'castle'
def git(*args):
    return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
assert git('rev-parse','HEAD')=='0779dbe3e3658d9c6899c43957f01ef4f8a538f8'
assert git('rev-parse','HEAD^{tree}')=='45d00cf2e1d1e4bc2455baa90b2775b672bd9092'
sweep=SourceFileLoader('sweep',str(repo/'scripts/stage4b/wave7/sweep.py')).load_module()
doc=sweep.COMPARE_DOC
shapes=sweep.read(doc)
assert len(shapes)==31
asm=json.loads(doc.read_text())
mapping={i['id']:i['definition_id'] for i in asm['instances']}
sums={}
for name in ('SHA256SUMS','wave2-SHA256SUMS','wave3-SHA256SUMS','wave7-SHA256SUMS'):
    for l in (repo/'docs/stage4b'/name).read_text().splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})\s+\*?(.+)',l.strip())
        if m:sums[m[2]]=m[1]
def record(p):
    rel=str(p.relative_to(repo))
    data=p.read_bytes()
    sha=hashlib.sha256(data).hexdigest()
    assert sums[rel]==sha,(rel,sums.get(rel),sha)
    return dict(path=rel,bytes=len(data),sha256=sha)
parts={}
for definition in sorted(set(mapping.values())):
    p=sweep.PARTS[definition]
    step=Part.read(str(p))
    native=p.with_suffix('.FCStd')
    doc1=FC.openDocument(str(native))
    cand=[o for o in doc1.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.isValid() and len(o.Shape.Solids)==1 and abs(o.Shape.Volume-step.Volume)<.01]
    matches=[]
    for o in cand:
        s=o.Shape
        overlap=s.common(step).Volume
        if abs(step.Volume-overlap)<.01 and abs(s.Volume-overlap)<.01:
            matches.append((o.Name,s.Volume,overlap))
    assert matches, (definition,[(x.Name,x.Shape.Volume) for x in cand])
    parts[definition]={'step':record(p),'fcstd':record(native),'native_common':matches,'step_volume_mm3':step.Volume,'step_box_mm':sweep.bounds(step)}
    FC.closeDocument(doc1.Name)
groups={
    'leaf_left_timber': [n for n in shapes if re.match('^L-(B0[1-6]|R0[12])$',n)],
    'leaf_right_timber': [n for n in shapes if re.match('^R-(B0[1-6]|R0[12])$',n)],
    'both_posts':['L-post','R-post'],
    'lintel':['lintel'],
    'all_metal_hardware':[n for n in shapes if '-pin-' in n or '-bearing-' in n],
    'both_feet':['L-foot','R-foot'],
    'both_temporary_bases':['L-base','R-base'],
}
def center(rows,weight):
    return [sum(weight[s]*shapes[s].CenterOfMass[i] for s in rows)/sum(weight[s] for s in rows) for i in range(3)]
groups['all_timber']=sum((groups[k] for k in ['leaf_left_timber','leaf_right_timber','both_posts','lintel']),[])
group_data={}
for k,rows in groups.items():
    vols={s:shapes[s].Volume for s in rows}; vol=sum(vols.values())
    group_data[k]={'instances':rows,'volume_mm3':vol,'center_mm':center(rows,vols)}
    if k in ('all_timber','leaf_left_timber','leaf_right_timber','both_posts','lintel'):
        group_data[k]['mass_kg_at_350_500_650']= [vol*1e-9*d for d in (350,500,650)]
# Distinct from contact/adhesion: intersections of coplanar finite BRep faces.
contacts={}
for side in ('L','R'):
    for a,b in [('post','foot'),('foot','base')]+[(f'bearing-{i}','post') for i in (0,1)]+[(f'pin-{i}',f'bearing-{i}') for i in (0,1)]:
        aa,bb=side+'-'+a,side+'-'+b
        contacts[f'{aa}/{bb}']={'area_mm2':sweep.face_area(shapes[aa],shapes[bb]),'min_separation_mm':shapes[aa].distToShape(shapes[bb])[0]}
    contacts[f'{side}-post/lintel']={'area_mm2':sweep.face_area(shapes[side+'-post'],shapes['lintel']),'min_separation_mm':shapes[side+'-post'].distToShape(shapes['lintel'])[0]}
    b=shapes[side+'-base']
    bottom=[f for f in b.Faces if f.BoundBox.ZLength<1e-6 and abs(f.BoundBox.ZMin-b.BoundBox.ZMin)<1e-6]
    contacts[f'{side}-base/nominal_plane']={'max_area_mm2':sum(f.Area for f in bottom),'z_mm':b.BoundBox.ZMin,'caution':'potential geometry only, not terrain contact'}
g=9.80665
st=[]
for density in (350,500,650):
    mass=group_data['all_timber']['volume_mm3']*1e-9*density
    reaction=mass*g/2
    st.append({'timber_density_kg_m3':density,'mass_kg':mass,'symmetric_reaction_kN_each':reaction/1000,'average_kPa_if_full_contact_each':{
        'post_foot':reaction/.09/1000,'foot_base':reaction/.2116/1000,'base_nominal_plane':reaction/.5184/1000}})
leaf=[]
for side,sgn,k in [('L',-1,'leaf_left_timber'),('R',1,'leaf_right_timber')]:
    d=group_data[k];x,y,z=d['center_mm'];rx=x-sgn*1800;ry=y-200
    r=math.hypot(rx,ry); moment=[m*g*r*1e-6 for m in d['mass_kg_at_350_500_650']]
    leaf.append({'side':side,'pivot_xy_mm':[sgn*1800,200],'center_from_axis_mm':[rx,ry,z],'horizontal_offset_mm':r,'illustrative_gravity_bending_kNm_at_350_500_650':moment,'ideal_1700_mm_bearing_pair_kN_at_350_500_650':[m/1.7 for m in moment]})
out=dict(head=git('rev-parse','HEAD'),tree=git('rev-parse','HEAD^{tree}'),versions={'freecad':FC.Version(),'occt':Part.OCC_VERSION},assembly=record((repo/'assembly/stage4b-wave7/example.json')),frame='assembly Z-up millimetres; standalone solids registered from metre placements; shapes closed',parts=parts,group_data=group_data,contacts=contacts,illustrative_symmetric_only=st,leaf=leaf,hardware_at_7850_kg_m3=group_data['all_metal_hardware']['volume_mm3']*1e-9*7850)
print(json.dumps(out,ensure_ascii=False,indent=2))
(here/'d4200-mass.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
