"""FJ–FN: fixed terrain excerpt and inherited E5-MIX reference; not construction."""
import csv, hashlib, json, math, pathlib as P, struct, sys, zipfile
zip_path=P.Path(sys.argv[1]); z=zipfile.ZipFile(zip_path)
glb='R12/previous/viewer/assets/honmaru-A.glb'
b=z.read(glb)
assert hashlib.sha256(b).hexdigest()=='3db8771ddc40b651c14ecb27adeaa650009f42998e1a425f96bec0af42b36f1b'
def J(p):return json.loads(z.read(p))
study=J('Civil/R14-East-Study.json')
old=J('Actual-East-Study.json')
assert study['epsg']==old['epsg']==6676 and study['terrainSha256']==old['terrainSha256']=='4da1dea8ef87e7bb0dbeb3a0edbf9959f2e93b5753343bb9224eee44bd10c850'
mix=study['candidates']['E5-MIX']
before=mix['rows']
assert b[:4]==b'glTF'
l=struct.unpack_from('<I',b,12)[0]; hdr=json.loads(b[20:20+l]); ib=28+l
def unpack(k,fmt):
 a=hdr['accessors'][k]; v=hdr['bufferViews'][a['bufferView']]
 return [struct.unpack_from(fmt,b,ib+v.get('byteOffset',0)+a.get('byteOffset',0)+i*v.get('byteStride',struct.calcsize(fmt))) for i in range(a['count'])]
v=unpack(0,'<3f'); ix=[i for i, in unpack(3,'<I')]; terrain={}
for i in range(0,len(ix),3):
 tri=[v[q] for q in ix[i:i+3]]
 x=min(p[0] for p in tri); y=min(p[2] for p in tri)
 if x>=174 and x<=188 and y>=-45 and y<=-28: terrain.setdefault((x,y),[]).append(tri)
def get(x,y):
 cell=(math.floor(x-.5)+.5,math.floor(y-.5)+.5)
 for (ax,az,ay),(bx,bz,by),(cx,cz,cy) in terrain.get(cell,[]):
  d=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
  if not d: continue
  u=((x-ax)*(cy-ay)-(cx-ax)*(y-ay))/d
  w=((bx-ax)*(y-ay)-(x-ax)*(by-ay))/d
  if min(u,w,1-u-w)>=-1e-8: return az+u*(bz-az)+w*(cz-az)
 raise ValueError(f'no terrain coverage x={x}, y={y}')
err=[abs(get(x,y)-zg)*1000 for row in before for x,y,zg,*_ in row]
e2=next(r for r in old['routes'] if r['id']=='E2')
x0,y0,z0=e2['stations'][-1]['east'],e2['stations'][-1]['south'],e2['stations'][-1]['design']
dx=x0-e2['stations'][-2]['east']; dy=y0-e2['stations'][-2]['south']
angle=math.atan2(dy,dx)
target_tol=.005
def crossing(a,b,c,d):
 def cross(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
 return cross(a,b,c)*cross(a,b,d)<-1e-12 and cross(c,d,a)*cross(c,d,b)<-1e-12
def test(length,turn,side_width,drain_side):
 u=(math.cos(angle+math.radians(turn)),math.sin(angle+math.radians(turn)))
 # Begin with the exact inherited end-station section basis. Blend into the study heading.
 n0=((before[-1][24][0]-before[-1][0][0])/1.32,(before[-1][24][1]-before[-1][0][1])/1.32)
 # Heading smoothly rotates, so there is no sudden corner at the original route end.
 ds=length/24
 centers=[(x0,y0,n0)]
 for i in range(1,25):
  a=angle+math.radians(turn)*((i-.5)/24)
  last=centers[-1]
  centers.append((last[0]+ds*math.cos(a),last[1]+ds*math.sin(a),(-math.sin(a),math.cos(a))))
 en=centers[-1]; z_end=get(en[0],en[1])
 rows=[]
 for j,(x,y,n) in enumerate(centers):
  t=j/24
  xc=[-(.60+side_width),-(.60+side_width/2),-.60,-.30,0,.30,.60,.60+side_width/2,.60+side_width]
  zmid=z0+(z_end-z0)*t
  row=[]
  for q in xc:
   xx=x+n[0]*q; yy=y+n[1]*q; ground=get(xx,yy)
   # Road pad is flat at seam; optional 2% crossfall changes linearly. Outer side is original terrain.
   edge=max(-.6,min(.6,q)); desired=zmid+edge*drain_side*.02*t
   blend=min(1,(.6+side_width-abs(q))/side_width)
   if j==0 and abs(q)>.6:
    # Match inherited virtual 60mm band rather than claiming all new flank terrain continuous at the seam.
    blend=max(0,(.66-abs(q))/.06)
   row.append([xx,yy,ground,ground+(desired-ground)*blend,q])
  rows.append(row)
 # Sample-based signed volume integration with sign boundary clipped per projected triangle.
 def signed(t,sign):
  tt=[(a[0],a[1],sign*(a[3]-a[2])) for a in t]
  pp=[]
  for a,b in zip(tt,tt[1:]+tt[:1]):
   if a[2]>=0: pp.append(a)
   if (a[2]>=0)!=(b[2]>=0):
    ratio=a[2]/(a[2]-b[2]); pp.append((a[0]+ratio*(b[0]-a[0]),a[1]+ratio*(b[1]-a[1]),0))
  return sum(area(pp[0],a,b)*(pp[0][2]+a[2]+b[2])/3 for a,b in zip(pp[1:],pp[2:]))
 def area(a,b,c):return abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
 cut=fill=0
 folds=0
 for a,b in zip(rows,rows[1:]):
  for p,q,r,s in zip(a,a[1:],b,b[1:]):
   for t in ((p,q,r),(r,q,s)):
    cut+=signed(t,-1); fill+=signed(t,1)
    assert area(*t)>1e-9
    aa,bb,cc=t
    sign=(bb[0]-aa[0])*(cc[1]-aa[1])-(bb[1]-aa[1])*(cc[0]-aa[0])
    if sign>=0: folds+=1
 contour=[a[0] for a in rows]+[a[-1] for a in rows[::-1]]
 crosses=sum(crossing(a,b,c,d) for i,(a,b) in enumerate(zip(contour,contour[1:]+contour[:1])) for j,(c,d) in enumerate(zip(contour,contour[1:]+contour[:1])) if j>i+1 and not (i==0 and j==len(contour)-1))
 terminal=max(abs(r[3]-r[2]) for r in rows[-1][2:7])
 # Road-to-known-terrain residual is checked across full terminal section, not just centre.
 flaw=max(abs(a[3]-b[3])/abs(a[4]-b[4]) for row in rows[1:] for a,b in list(zip(row,row[1:]))[:2]+list(zip(row,row[1:]))[-2:])
 dl=4 if not drain_side else 2 if drain_side>0 else 6
 drn=[r[dl][3] for r in rows]; positives=sum(y-x>target_tol for x,y in zip(drn,drn[1:]))
 return dict(id=f'L{length:g}-T{turn:+g}-W{side_width:g}-C{drain_side:+g}',lengthM=length,turnDeg=turn,sideWidthM=side_width,crossfallPct=drain_side*2,gradePct=(z_end-z0)/length*100,
   terminalRoadGapMm=terminal*1000,terminalCenterGapMm=abs(rows[-1][4][3]-rows[-1][4][2])*1000,maximumSampledFlankSlopePct=100*flaw,cutM3=cut,fillM3=fill,foldTriangles=folds,properBoundaryCrossings=crosses,drainInvertAlongScreeningRises=positives,outfall='UNKNOWN—not connected/identified',profile=rows)
cases=[test(l,a,w,c) for l,a,w,c in ((.75,0,.6,0),(1.5,0,.6,0),(1.5,0,.9,0),(1.5,-15,.9,0),(1.5,15,.9,0),(1.5,0,.9,1),(1.5,0,.9,-1),(2.25,0,.9,0))]
# Diagnostic classifications based on research values only, not universally safe limits.
for case in cases:
 case['flags']=[label for bad,label in (
  (case['terminalRoadGapMm']>50,'terminal full-width mismatch >50 mm'),
  (abs(case['gradePct'])>15,'longitudinal grade >15%'),
  (case['maximumSampledFlankSlopePct']>50,'flank >50%'),
  (bool(case['foldTriangles']),'triangle fold'),
  (bool(case['properBoundaryCrossings']),'boundary crossing'),
  (True,'outfall and ground/support NOT VERIFIED')) if bad]
 for alpha in (0,.5,1): case[f'extensionImportScenario{int(alpha*100)}M3']=max(0,case['fillM3']-alpha*case['cutM3'])
summary=dict(epsg=6676,originEN=study['originEN'],terrain_original_sha256_unavailable=study['terrainSha256'],terrain_mesh_sha256=hashlib.sha256(b).hexdigest(),
 origin_description='R14 Windows kit fixed R12-derived honmaru-A GLB; same terrain sample test, not original GeoTIFF',
 theta='positive turn in local E/ South axis; E5-MIX/BR-D unchanged; longitudinal slopes and smooth-turn extensions reference only',
 overlap_n=len(err), max_overlap_delta_mm=max(err), mean_overlap_delta_mm=sum(err)/len(err),
 manifest_class='形状感度研究・施工設計未成立',source_reference=mix['metrics'],cases=cases)
assert max(err)<1.0
P.Path('civil-results.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
fields=[k for k in cases[0] if k not in ('profile','flags')]
with open('civil-results.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader();w.writerows(cases)
def svg(case, cross=False):
 rr=case['profile']
 curves=[[ (v[4],v[i]) for v in rr[-1]] for i in (2,3)] if cross else [[(j*case['lengthM']/24,r[4][i]) for j,r in enumerate(rr)] for i in (2,3)]
 xs=[x for a in curves for x,_ in a]; ys=[y for a in curves for _,y in a]; xmax,xmin=max(xs),min(xs); ymax,ymin=max(ys),min(ys)
 def path(points):return ' '.join(f'{55+580*(x-xmin)/(xmax-xmin):.1f},{190-125*(y-ymin)/max(0.03,ymax-ymin):.1f}' for x,y in points)
 title='終端横断図' if cross else '中心縦断図'
 return f"""<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}" viewBox="0 0 690 240"><rect width="690" height="240" fill="#fffaf1"/><g font-family="sans-serif" fill="#132c2b"><text x="25" y="28" font-size="18">{title} — {case['id']}</text><text x="25" y="50" font-size="13">実地採用不可・鉛直誇張。濃緑：固定地形面／朱：計画面</text><text x="55" y="213" font-size="12">{xmin:.2f} m</text><text x="585" y="213" font-size="12">{xmax:.2f} m</text><text x="55" y="229" font-size="12">標高範囲 {ymin:.3f}–{ymax:.3f} m</text></g><path d="M55 65v125h580" fill="none" stroke="#647573"/><polyline fill="none" stroke="#17644c" stroke-width="3" points="{path(curves[0])}"/><polyline fill="none" stroke="#a23a24" stroke-width="2" stroke-dasharray="5 4" points="{path(curves[1])}"/></svg>"""
P.Path('civil-long.svg').write_text(svg(cases[2]))
P.Path('civil-terminal.svg').write_text(svg(cases[2],True))
print('overlap n',len(err),'max mm',max(err))
for r in cases:print(r['id'],[round(r[k],3) for k in ('gradePct','terminalRoadGapMm','maximumSampledFlankSlopePct','cutM3','fillM3')],r['foldTriangles'],r['properBoundaryCrossings'])
