#!/usr/bin/env python3
"""Generate isolated R12 additions from editable layout, locked R11 design terrain, and fixed R11 references."""
import argparse,csv,hashlib,html,json,math,struct,sys
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--r11',type=Path,required=True)
parser.add_argument('--dem',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--layout',type=Path,default=Path(__file__).with_name('layout.json'))
args=parser.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(args.r11/'design'))
from terrain import Terrain,area,clip,PIN,ORIGIN
cfg=json.loads(args.layout.read_text())
if (cfg['schema'],cfg['lockedR11'],cfg['lockedR11Tree'],cfg['crs'],cfg['unit'],cfg['originEN'],cfg['demSha256']) != ('r12-landscape-layout/v1','6eba9a8ac338464cbaf3ec15c8435cd781a6ce5e','024f2f0a030a4b4be1769998fdd57b26ddf474e7','EPSG:6676','m',list(ORIGIN),PIN):
 raise ValueError('fixed contract mismatch')
t=Terrain(args.dem)
paths={'facilities':'previous/facility-register.json','routes':'previous/viewer/features-r6.json','overview':'previous/viewer/assets/overview-R6-A.glb'}
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
expected={'facilities':'2a8a05cee975c1fde1e0ede7c00e3b64ae87d3d07176de7b346088b288d7775c','routes':'8e130e1de795e30e1706fe5455ac66a5f781378a3cefcbb712bcd973afd58dde','overview':'efe500878d6a3258f5d50fb5e226f280fd8afabf9e737f10413867d56e73b52a'}
for k,p in paths.items():
 if digest(args.r11/p)!=expected[k]: raise ValueError('wrong fixed viewer input '+k)
facilities=json.loads((args.r11/paths['facilities']).read_text())['facilities'];routes=json.loads((args.r11/paths['routes']).read_text())['routes']
fs={f['id']:f for f in facilities}
if len(facilities)!=15 or len(fs)!=15 or len(routes)!=8 or len({r['id'] for r in routes})!=8: raise ValueError('protected register count mismatch')
colors={'wood':[.28,.135,.062,1], 'sanno':[.67,.40,.18,1], 'daizaki':[.57,.51,.28,1]}
tris=[]
def triangle(kind,*pts): tris.append((kind,pts))
def quad(kind,a,b,c,d): triangle(kind,a,b,c);triangle(kind,a,c,d)
def box(x0,x1,y0,y1,s0,s1):
 a,b,c,d=[(x,y0,s) for x,s in [(x0,s0),(x1,s0),(x1,s1),(x0,s1)]]; e,f,g,h=[(x,y1,s) for x,s in [(x0,s0),(x1,s0),(x1,s1),(x0,s1)]]
 for q in [(a,b,c,d),(h,g,f,e),(a,e,f,b),(b,f,g,c),(c,g,h,d),(d,h,e,a)]: quad('wood',*q)
def face_ribbon(foot,col,bias):
 wanted=area(foot);total=0.; positive=0
 if sum(x*v-y*u for (x,y),(u,v) in zip(foot,foot[1:]+foot[:1]))<0: foot=foot[::-1]
 for i in range(math.floor(min(v[0] for v in foot)-t.x),math.ceil(max(v[0] for v in foot)-t.x)):
  for j in range(math.floor(min(v[1] for v in foot)-t.s),math.ceil(max(v[1] for v in foot)-t.s)):
   x,s=t.x+i,t.s+j
   for tri in ([(x,s),(x+1,s),(x,s+1)],[(x+1,s),(x+1,s+1),(x,s+1)]):
    p=clip(foot,tri)
    if len(p)<3 or area(p)<1e-11: continue
    total+=area(p)
    a=[(x,t.interp(x,s)+bias,s) for x,s in p]
    for n in range(1,len(p)-1):
     if area([p[0],p[n],p[n+1]])>1e-11: triangle(col,a[0],a[n+1],a[n]);positive+=1
 if abs(total-wanted)>1e-6 or positive==0: raise ValueError('partial coverage')
 return total
def strip_points(points,width):
 dirs=[]
 for (x,s),(X,S) in zip(points,points[1:]):
  L=math.hypot(X-x,S-s)
  if L<1.: raise ValueError('invalid short strip')
  dirs.append((-(S-s)/L,(X-x)/L))
 edge=[]
 for i,(x,s) in enumerate(points):
  a,b=dirs[max(0,i-1)],dirs[min(i,len(dirs)-1)]
  v=(a[0]+b[0],a[1]+b[1]); dot=v[0]*b[0]+v[1]*b[1]
  if dot<.8: raise ValueError('unsupported sharp corner')
  dx,ds=(q*width/(2*dot) for q in v)
  edge.append(((x+dx,s+ds),(x-dx,s-ds)))
 return edge
records=[];old=0
for p in cfg['placements']:
 f=fs[p['facility']]
 if p['class']!='C' or f['view']!=p['view'] or not f.get('observationalWindow'): raise ValueError('placement classification/view')
 E,S=ORIGIN
 a=f['observationalWindow']
 for x,s in p['points']:
  if not a[0]+1.5<=x<=a[2]-1.5 or not a[1]+1.5<=-s<=a[3]-1.5: raise ValueError('outside fixed observation window')
 rows=[];areaM2=0
 if p['kind']=='fence':
  (x,s),(X,S)=p['points']
  n=round((X-x)/p['postIntervalM'])
  if S!=s or n<1 or abs(n*p['postIntervalM']-(X-x))>1e-10: raise ValueError('east-west fence grid required')
  heights=[]
  for i in range(n+1):
   xx=x+i*p['postIntervalM'];z=t.interp(xx,s);heights.append(z)
   rows.append((xx,z,s));hw=p['postWidthM']/2
   reg=t.region([(xx-hw,s-hw),(xx+hw,s-hw),(xx+hw,s+hw),(xx-hw,s+hw)],lambda e,n:z-p['intentionalEmbedM'])
   if reg['deltaMaxM']>=0: raise ValueError('post base not embedded across fixed TIN footing')
   box(xx-hw,xx+hw,z-p['intentionalEmbedM'],z+p['heightM'],s-hw,s+hw)
  for i in range(n):
   start=x+i*p['postIntervalM'];end=start+p['postIntervalM'];q=p['railCrossSectionM']/2
   for h in p['railOffsetsM']:
    z0=heights[i]+h;z1=heights[i+1]+h
    v=[(u,y+dy,s+ds) for u,y in [(start,z0),(end,z1)] for dy,ds in [(-q,-q),(-q,q),(q,q),(q,-q)]]
    for a0,b0,c0,d0 in [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]: quad('wood',v[a0],v[b0],v[c0],v[d0])
 elif p['kind']=='ribbon':
  edges=strip_points(p['points'],p['widthM']); dist0=0
  for i,((x,s),(X,S)) in enumerate(zip(p['points'],p['points'][1:])):
   u,v=edges[i];U,V=edges[i+1]
   areaM2+=face_ribbon([u,v,V,U],'sanno' if 'SANNO' in p['id'] else 'daizaki',p['displayOffsetM'])
   d=math.hypot(X-x,S-s);n=math.ceil(d/.25)
   for j in range(n):
    xx=x+(X-x)*j/n;ss=s+(S-s)*j/n
    rows.append((xx,t.interp(xx,ss),ss))
  x,s=p['points'][-1];rows.append((x,t.interp(x,s),s))
 else: raise ValueError('unsupported type')
 lengths=[math.hypot(X-x,S-s) for (x,_,s),(X,_,S) in zip(rows,rows[1:])]
 maxgrade=max((abs(Y-y)/d*100 for d,(_,y,_),(_,Y,_) in zip(lengths,rows,rows[1:])),default=None)
 rec=dict(p,triangles=len(tris)-old,firstTriangle=old,geometryLink='R12-landscape.glb',referenceFacility=f['name'],declaredAreaM2=areaM2 if areaM2 else None,modeledCutM3=0,modeledFillM3=0,centerlineLengthM=sum(lengths),centerlineMaxSampleGradePct=maxgrade,gradesUseApproxQuarterMSampling=p['kind']=='ribbon',anchorsLocal=rows,polylineEN=[[x+E,S-s] for x,_,s in rows],definitiveConnection='UNKNOWN',engineeringStatus='UNKNOWN')
 records.append(rec);old=len(tris)
out=args.out
if not out.is_dir(): raise ValueError('use a dedicated output dir')
# Mesh per alternative, no world transform. Positions absolute Y on R11 conventions. Flat face normals.
j={'asset':{'version':'2.0','generator':'R12 additive landscape'},'extensionsUsed':['KHR_materials_unlit'],'scene':0,'scenes':[{'nodes':list(range(len(records)))}],'nodes':[],'meshes':[],'materials':[],'bufferViews':[],'accessors':[],'buffers':[]}; payload=bytearray()
obj=['# R12 editable geometry, local east / absolute elevation / local south, m','mtllib R12-landscape.mtl'];mtl=[];vid=1
for i,p in enumerate(records):
 a0=p['firstTriangle'];fa=tris[a0:a0+p['triangles']];kind=fa[0][0];vs=[v for _,tx in fa for v in tx]
 buff=struct.pack('<'+str(3*len(vs))+'f',*[n for v in vs for n in v]);offset=len(payload);payload+=buff
 j['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(buff),'target':34962})
 j['accessors'].append({'bufferView':i,'componentType':5126,'count':len(vs),'type':'VEC3','min':[min(w[k] for w in vs) for k in range(3)],'max':[max(w[k] for w in vs) for k in range(3)]})
 j['nodes'].append({'mesh':i,'name':p['id'],'extras':{'evidenceClass':'C','facility':p['facility']}})
 j['meshes'].append({'name':p['id'],'primitives':[{'attributes':{'POSITION':i},'material':i}]})
 j['materials'].append({'name':kind,'extensions':{'KHR_materials_unlit':{}},'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':colors[kind]}})
 obj.extend(['o '+p['id'],'usemtl '+kind])
 for v in vs: obj.append('v %.9f %.9f %.9f'%tuple(v))
 for k in range(0,len(vs),3): obj.append(f'f {vid+k} {vid+k+1} {vid+k+2}')
 vid+=len(vs)
 mtl.extend(['newmtl '+kind,'Kd '+' '.join(map(str,colors[kind][:3]))])
j['buffers']=[{'byteLength':len(payload)}]
b=json.dumps(j,ensure_ascii=True,separators=(',',':')).encode();b+=b' '*((-len(b))%4)
data=struct.pack('<4sII',b'glTF',2,28+len(b)+len(payload))+struct.pack('<I4s',len(b),b'JSON')+b+struct.pack('<I4s',len(payload),b'BIN\0')+payload
(out/'R12-landscape.glb').write_bytes(data);(out/'R12-landscape.obj').write_text('\n'.join(obj)+'\n');(out/'R12-landscape.mtl').write_text('\n'.join(mtl)+'\n')
ret={'layoutContract':cfg,'protectedSourceSha256':expected,'protectedFacilityIds':list(fs),'protectedRouteIds':[r['id'] for r in routes],'geometrySha256':{ext:digest(out/f'R12-landscape.{ext}') for ext in ['glb','obj','mtl']},'placements':records,
'moderation':{'A':'固定現況DEM／R11既存表示。城郭の当時地形とは同一でない。','B':'公式資料に根拠のある既存位置・遺構の参照。R12で昇格・新規確定なし。','C':'本追加の木柵・路面。座標は表示候補。','D':'既存参考線や画面ラベル。史実・通行線ではない。'}}
(out/'landscape-register.json').write_text(json.dumps(ret,ensure_ascii=False,indent=2)+'\n')
with (out/'landscape-civil.csv').open('w',newline='') as h:
 w=csv.writer(h);w.writerow(['id','facility','chainage_m','easting_m','northing_m','ground_m','modeled_cut_m3','modeled_fill_m3','drainage_external','historic_connection']);
 for p in records:
  l=0.;last=None
  for x,y,z in p['anchorsLocal']:
   if last:l+=math.hypot(x-last[0],z-last[1])
   w.writerow([p['id'],p['facility'],f'{l:.4f}',f'{ORIGIN[0]+x:.6f}',f'{ORIGIN[1]-z:.6f}',f'{y:.6f}',0,0,'UNKNOWN','UNKNOWN'])
   last=x,z
# Report independent graphic: metric scale plan and terrain-attached profile; values are design, not surveyed dimensions.
for p in records:
 rows=p['anchorsLocal']; label=html.escape(p['label']); xp=[v[0] for v in rows];zp=[v[2] for v in rows];hp=[v[1] for v in rows];x0,z0=min(xp),min(zp);scale=min(485/(max(xp)-x0+2),132/(max(zp)-z0+2))
 plan=' '.join(f'{54+(x-x0+.7)*scale:.2f},{91+(z-z0+.7)*scale:.2f}' for x,_,z in rows)
 chain=[0.]
 for (x,_,s),(X,_,S) in zip(rows,rows[1:]):chain.append(chain[-1]+math.hypot(X-x,S-s))
 h0=min(hp)-.1;hspan=max(hp)-h0+.15;profile=' '.join(f'{54+535*d/chain[-1]:.2f},{458-150*(h-h0)/hspan:.2f}' for d,h in zip(chain,hp))
 fig=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 655 520" role="img" aria-label="{label} 平面・縦断"><rect width="655" height="520" fill="#f9f4e7"/><g fill="#352d25" font-family="sans-serif" font-size="15"><text x="24" y="32">{label}</text><text x="24" y="55">推定C｜EPSG:6676 m｜施工図・史実・安全認定ではない</text><text x="24" y="84">平面　北 ↑（画面下＝南）｜紫は参考中心線</text><text x="52" y="258">中心線 {p['centerlineLengthM']:.2f} m　｜　北矢印と 1 m スケール</text><text x="24" y="294">現況TIN縦断｜縦方向を拡大</text><text x="54" y="481">0 m</text><text x="530" y="481">{chain[-1]:.2f} m</text><text x="54" y="508">標高 {min(hp):.3f}〜{max(hp):.3f} m</text></g><path d="M54 306V458H596" fill="none" stroke="#997f66"/><path d="M52 222h{scale:.2f}" stroke="#2f5a49" stroke-width="3"/><polyline points="{plan}" fill="none" stroke="#77356c" stroke-width="4"/><polyline points="{profile}" fill="none" stroke="#2f5a49" stroke-width="3"/></svg>'''
 (out/(p['id']+'-plan-profile.svg')).write_text(fig+'\n')
print(json.dumps({'retained':{'facilities':len(fs),'referenceRoutes':len(routes)},'newPlacements':[{'id':p['id'],'triangles':p['triangles'],'lengthM':p['centerlineLengthM'],'maxCenterlineSampleGradePct':p['centerlineMaxSampleGradePct'],'planAreaM2':p['declaredAreaM2']} for p in records],'status':cfg['status']},ensure_ascii=False,indent=2))
