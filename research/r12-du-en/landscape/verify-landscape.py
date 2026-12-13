#!/usr/bin/env python3
"""Independent of generator code: extract GLB buffers and compare to OBJ, ledger, and fixed visual terrain triangles."""
import argparse, collections, copy, csv, hashlib, json, math, struct
from pathlib import Path
ap=argparse.ArgumentParser()
ap.add_argument('--r11',required=True,type=Path);ap.add_argument('--out',required=True,type=Path)
a=ap.parse_args()
def read(p):
 content=p.read_bytes();tag,v,l=struct.unpack_from('<4sII',content)
 assert (tag,v,l)==(b'glTF',2,len(content))
 count,s=struct.unpack_from('<I4s',content,12);assert s==b'JSON'
 j=json.loads(content[20:20+count]);ln,s=struct.unpack_from('<I4s',content,20+count);assert s==b'BIN\0' and ln==len(content)-28-count
 b=content[28+count:]
 def readacc(i):
  d=j['accessors'][i];v=j['bufferViews'][d['bufferView']]; pos=v.get('byteOffset',0)+d.get('byteOffset',0);f={('VEC3',5126):'3f',('SCALAR',5125):'I'}[d['type'],d['componentType']]
  return list(struct.iter_unpack('<'+f,b[pos:pos+struct.calcsize('<'+f)*d['count']]))
 return j,readacc
class Ground:
 def __init__(self,p):
  j,r=read(p);m=j['meshes'][0]['primitives'][0];v=r(m['attributes']['POSITION']); i=[x[0] for x in r(m['indices'])]
  self.g=collections.defaultdict(list)
  for c0,c1,c2 in zip(i[::3],i[1::3],i[2::3]):
   tri=(v[c0],v[c1],v[c2])
   for x in range(math.floor(min(p[0] for p in tri)),math.floor(max(p[0] for p in tri))+1):
    for s in range(math.floor(min(p[2] for p in tri)),math.floor(max(p[2] for p in tri))+1):self.g[x,s].append(tri)
 def at(self,x,s):
  for (a,y,b),(c,Y,d),(e,z,f) in self.g[math.floor(x),math.floor(s)]:
   den=(d-f)*(a-e)+(e-c)*(b-f)
   if abs(den)<1e-10:continue
   u=((d-f)*(x-e)+(e-c)*(s-f))/den;v=((f-b)*(x-e)+(a-e)*(s-f))/den
   if -1e-10<=u and -1e-10<=v and u+v<=1+1e-10:return u*y+v*Y+(1-u-v)*z
  raise ValueError('terrain gap')
gld=a.out/'R12-landscape.glb';j,access=read(gld);ledger=json.loads((a.out/'landscape-register.json').read_text()); lock=ledger['layoutContract']
assert [x['name'] for x in j['nodes']]==[r['id'] for r in ledger['placements']]
o=(a.out/'R12-landscape.obj').read_text().splitlines();vv=[tuple(map(float,l.split()[1:])) for l in o if l.startswith('v ')];ff=[tuple(map(int,l.split()[1:])) for l in o if l.startswith('f ')]
assert all(f==(k,k+1,k+2) for k,f in zip(range(1,len(vv),3),ff))
assert len(ff)==len(vv)//3==376
def verify_shapes(j,access,ledger,vertices):
 off=0
 assert lock['unit']=='m'
 for n,r in zip(j['nodes'],ledger['placements'],strict=True):
  assert n['name']==r['id'] and n['extras']['evidenceClass']=='C' and not any(k in n for k in ('translation','scale','matrix','rotation'))
  m=j['meshes'][n['mesh']]['primitives'][0];v=access(m['attributes']['POSITION'])
  assert len(v)==r['triangles']*3 and r['firstTriangle']*3==off
  for x,y in zip(v,vertices[off:off+len(v)],strict=True):
   assert max(abs(i-k) for i,k in zip(x,y,strict=True))<4e-5
  off+=len(v)
 assert off==len(vertices)
verify_shapes(j,access,ledger,vv)
lock_src=a.r11/'previous/viewer/assets'
overview=Ground(lock_src/'overview-R6-A.glb')
projection={}
for n,r in zip(j['nodes'],ledger['placements'],strict=True):
 fine=Ground(lock_src/r['detailA']); v=access(j['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION'])
 near=[fine.at(x,s)-h for x,h,s in r['anchorsLocal']]
 coarse=[overview.at(x,s)-h for x,h,s in r['anchorsLocal']]
 result={'anchors':len(near),'detailGroundMinusTerrain1mMinMaxM':[min(near),max(near)],'overviewGroundMinusTerrain1mMinMaxM':[min(coarse),max(coarse)]}
 if r['kind']=='ribbon':
  gap=[h-fine.at(x,s) for x,h,s in v];wide=[h-overview.at(x,s) for x,h,s in v]
  assert max(abs(k-r['displayOffsetM']) for k in gap)<.00005
  result.update({'fineRibbonClearanceMinMaxM':[min(gap),max(gap)],'wholeRibbonClearanceMinMaxM':[min(wide),max(wide)],'wholeVerticesOccluded':sum(k<0 for k in wide),'vertexCount':len(wide)})
 else:
  result['fenceBaseMinMaxM']=list(map(float,[min(y-fine.at(x,s) for x,y,s in v),max(y-fine.at(x,s) for x,y,s in v)]))
 projection[r['id']]=result
rows=list(csv.DictReader((a.out/'landscape-civil.csv').open()));assert len(rows)==sum(len(r['anchorsLocal']) for r in ledger['placements'])
for r in ledger['placements']:
 rr=[w for w in rows if w['id']==r['id']]
 for row,(x,y,s) in zip(rr,r['anchorsLocal'],strict=True):
  E,N=lock['originEN'];assert abs(float(row['easting_m'])-E-x)<5.001e-7 and abs(float(row['northing_m'])-N+s)<5.001e-7 and abs(float(row['ground_m'])-y)<5.001e-7
 assert all(w['historic_connection']==w['drainage_external']=='UNKNOWN' for w in rr)
def negative(name,mut):
 jj=copy.deepcopy(j); ll=copy.deepcopy(ledger); ww=list(vv);mut(jj,ll,ww)
 try: verify_shapes(jj,access,ll,ww)
 except (AssertionError,ValueError,KeyError):return name
 raise AssertionError('failed to reject drift: '+name)
bad=[negative('historical C was re-labelled B',lambda j,l,w:j['nodes'][0]['extras'].update(evidenceClass='B')),
negative('silent object translation',lambda j,l,w:j['nodes'][0].update(translation=[1,0,0])),
negative('wrong geometry ID',lambda j,l,w:j['nodes'][0].update(name='UNKNOWN')),
negative('OBJ vertex mismatch',lambda j,l,w:w.__setitem__(0,(1.,5.,9.)))]
for ext,exp in ledger['geometrySha256'].items():
 assert hashlib.sha256((a.out/('R12-landscape.'+ext)).read_bytes()).hexdigest()==exp
for id,p in {'facilities':'previous/facility-register.json','routes':'previous/viewer/features-r6.json','overview':'previous/viewer/assets/overview-R6-A.glb'}.items():
 assert hashlib.sha256((a.r11/p).read_bytes()).hexdigest()==ledger['protectedSourceSha256'][id]
print(json.dumps({'geometryTriangles':len(ff),'csvRows':len(rows),'testVerdict':'PASS','negativeRejected':bad,'projection':projection,'isIndependentActor':False,'sameAuthorSeparateCode':True},ensure_ascii=False,indent=2))
