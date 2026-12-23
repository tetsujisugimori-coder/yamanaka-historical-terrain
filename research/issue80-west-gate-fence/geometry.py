"""Independent-of-CAD planar and piecewise-linear geometry verification of the placements manifest."""
import math,re,json,sys
from pathlib import Path
from osgeo import ogr
import numpy as np
from place import *
WEB=Path(sys.argv[1]).resolve()
M=json.loads((HERE/'placements.json').read_text())
def poly(p):
 q=ogr.Geometry(ogr.wkbLinearRing)
 for x,y in p:q.AddPoint_2D(float(x),float(y))
 q.CloseRings()
 g=ogr.Geometry(ogr.wkbPolygon);g.AddGeometry(q);assert g.IsValid()
 return g
def corners(a,b,c,d):return np.array([[a,c],[b,c],[b,d],[a,d]])
def line(p):
 l=ogr.Geometry(ogr.wkbLineString)
 for x,y in p:l.AddPoint_2D(float(x),float(y))
 return l
def vertices(g):
 if g.GetGeometryCount(): 
  for i in range(g.GetGeometryCount()):yield from vertices(g.GetGeometryRef(i))
 else:
  for x,y,*_ in g.GetPoints():yield (x,y)
def fmt(x):return [round(float(y),6) for y in x]
def transformed(p,row):return rotate(p,math.radians(row['yaw_deg']))+[row['E'],row['N']]
def ar(g,b,i):
 a=g['accessors'][i];w=g['bufferViews'][a['bufferView']];assert 'byteStride' not in w
 n={'SCALAR':1,'VEC3':3}[a['type']]
 dtype={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']]
 o=a.get('byteOffset',0)+w.get('byteOffset',0);return np.frombuffer(b,dtype,a['count']*n,o).reshape(-1,n)
def parts(path):
 g,b=load_glb(path)
 for n in g['nodes']:
  assert not any(k in n for k in ('translation','rotation','scale','matrix'))
  for p in g['meshes'][n['mesh']]['primitives']:
   xyz=ar(g,b,p['attributes']['POSITION'])[:,[0,2,1]].astype(float)*[1,-1,1]
   if 'indices' in p: i=ar(g,b,p['indices']).ravel()
   else:i=np.arange(len(xyz))
   yield n['name'],xyz,i

cfg=json.loads((WEB/'config.json').read_text())
gates={}
for w in ['D4200','D2']:
 pp=[];radius=[]
 catalog={x['id']:x for x in cfg['packs'][w]['catalog']['definitions']}
 for r in cfg['packs'][w]['poses']['closed']['instances']:
  g,b=load_glb(WEB/'castle'/catalog[r['definition_id']]['glb'])
  unit=np.concatenate([ar(g,b,q['attributes']['POSITION']) for me in g['meshes'] for q in me['primitives']]).astype(float)[:,[0,2]]*[1,-1]
  xy=rotate(unit,r['yaw_quarters']*math.pi/2)+r['translation_m'][:2]
  if re.fullmatch('[LR]-(B0[1-6]|R0[12])',r['id']):
   sign=1 if r['id'].startswith('L') else -1
   pivot=np.array([-sign*(1.8 if w=='D4200' else 2.0),.2])
   xx=xy-pivot; radius.append(np.linalg.norm(xx,axis=1).max())
   xy=np.concatenate([rotate(xx,math.radians(i*sign))+pivot for i in range(91)])
  pp.append(rotate(xy,-math.pi/2)+[-.2,0])
 pp=np.concatenate(pp); pad=max(radius)*math.radians(.5)+.000001
 lim=[*(pp.min(axis=0)-pad),*(pp.max(axis=0)+pad)]
 gates[w]={'box':lim,'sampling_angle_deg':1.,'lipschitz_pad_m':pad}
 # 'closed' and all moving part envelopes. Fixed pin rotations bounded in swept plane by tiny cylindrical radius inside static jamb extents.
# Use the exact deck triangles + the center line buffered by 0.75 m, not just sample points.
basearr=list(parts(WEB/'approach/D3.glb'))
gr=basearr[0][1];assert gr.shape[0]==Z.size
ig=np.lexsort((gr[:,0],gr[:,1]));assert np.allclose(gr[ig][:,2].reshape(Z.shape),Z,atol=.000003)
dept=ogr.Geometry(ogr.wkbMultiPolygon)
for k in [1,2,4]:
 _,a,i=basearr[k]
 for t in a[i].reshape(-1,3,3):
  a2=t[:,:2]
  if abs(np.linalg.det(a2[1:]-a2[0]))>1e-9:dept.AddGeometry(poly(a2))
deck=dept.UnionCascaded()
rp=line([p for i,p in enumerate(P) if i==0 or not np.array_equal(P[i-1],p)])
corridor=deck.Union(rp.Buffer(.75,24))
def surf(poly0,xy):
    # For each intersected D3 cell, clip each affine triangle to the
    # rotated facet footprint. All extrema occur at clipped vertices.
    e1,n1=xy.min(0);e2,n2=xy.max(0)
    k0=np.floor((np.array([e1,n1])-[xmin,ymin])/Q).astype(int)
    k1=np.floor((np.array([e2,n2])-[xmin,ymin])/Q).astype(int)
    best=[]
    for iy in range(k0[1],k1[1]+1):
      for ix in range(k0[0],k1[0]+1):
        if ix<0 or iy<0 or ix+1>=Z.shape[1] or iy+1>=Z.shape[0]:raise ValueError('outside terrain')
        e=xmin+ix*Q;n=ymin+iy*Q
        four=corners(e,e+Q,n,n+Q)
        for inds in ([0,1,2],[0,2,3]):
            d=poly(four[inds]).Intersection(poly0)
            if not d.IsEmpty():
                xx=list(vertices(d))
                if xx:best.extend(z(xx))
    assert best
    return np.min(best),np.max(best)
files={j:list(parts(HERE/'source'/(j+'.glb'))) for j in ('fence','g0','g1','g2')}
stats={}
for k,v in M['variants'].items():
 stats[k]={}
 for pose in ([0] if k.startswith('C') else [0,1,2]):
  rows=[]
  for r in v['rows']:
   key='fence' if r['type']=='fence' else 'g'+str(pose)
   for name,xyz,i in files[key]:
    if key=='fence' and not name.startswith('U01_'):continue
    x1,y1,z1=xyz.min(0);x2,y2,z2=xyz.max(0);xy=transformed(corners(x1,x2,y1,y2),r); bounds=poly(xy)
    # For non-box rotated gate door a local envelope is conservative.
    a,b=surf(bounds,xy)
    overlaps=bounds.Intersection(corridor).GetArea()
    rows.append(dict(member=r['name']+'_'+name,lowest_minus_ground_m=fmt((r['H']+z1-b,r['H']+z1-a)), corridor_overlap_m2=round(overlaps,8),corridor_plan_separation_m=round(bounds.Distance(corridor),6),
    main_gate_conservative_plan_separation_m={k:round(bounds.Distance(poly(corners(g['box'][0],g['box'][2],g['box'][1],g['box'][3]))),6) for k,g in gates.items()}))
  stats[k][str(pose*45)]=rows
C=stats['C3']['0']
assert len(C)==14 and not any(r['corridor_overlap_m2'] for r in C)
assert all(r['lowest_minus_ground_m'][1]<0 for r in C if 'Post_' in r['member'])
assert all(r['lowest_minus_ground_m'][0]>.1 for r in C if 'Rail_' in r['member'])
assert all(min(r['main_gate_conservative_plan_separation_m'].values())>.5 for r in C)
# Intentional-failure controls projected geometry: C3 shifted toward center
# must produce ground float/protrusion or gate/route intrusions.
w=M['variants']['C3']['rows'][0]
xy=transformed(corners(-.075,.075,-.075,.075),dict(w,N=0,E=0))
assert not poly(xy).Intersection(corridor).IsEmpty()
assert all(r['lowest_minus_ground_m'][0]+1>0 for r in C if 'Post_' in r['member'])
out={'west_gate_motion_bounds':gates,'route_deck_and_nominal_buffer_m':.75,'exact_ground':'D3 PL triangles clipped per rectangular part or conservative horizontal envelope','faults':['1m upward displacement rejected as floating','centerline position rejected by overlap'],'results':stats}
(HERE/'geometry-results.json').write_text(json.dumps(out,allow_nan=False,ensure_ascii=False,indent=2)+'\n')
for k,poses in stats.items():
 for pose,rr in poses.items():
  print(k,pose,len(rr),'members, corridor overlaps',sum(r['corridor_overlap_m2']>0 for r in rr),'clipped footprint reserve m',min(r['corridor_plan_separation_m'] for r in rr),'main gate conservative separation m',min(min(r['main_gate_conservative_plan_separation_m'].values()) for r in rr))
print('C3 individual', C)
