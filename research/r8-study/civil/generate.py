"""Recompute R8 civil dataset from the exact R7 delivery ZIP. Requires Python 3 + NumPy."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import struct
import sys
import zipfile

import numpy as np

BASE = "f672501298500d0b71e4e13a3f802fdd545a1a96721e9a98d4a0e9dc2e3ea9e3"
file = Path(sys.argv[1])
if hashlib.sha256(file.read_bytes()).hexdigest() != BASE:
    raise SystemExit("R7 input SHA-256 mismatch")
z = zipfile.ZipFile(file)
used = {}
def raw(path):
    result = z.read(path)
    used[path] = hashlib.sha256(result).hexdigest()
    return result
def obj(path):
    return json.loads(raw(path))
def glb_sampler(filename):
    a = raw('viewer/assets/' + filename)
    hlen, = struct.unpack_from('<I', a, 12)
    h = json.loads(a[20:20+hlen])
    p = h['meshes'][0]['primitives'][0]
    assert len(h['nodes']) == len(h['meshes']) == 1 and not h['nodes'][0].keys() & {'matrix','translation','rotation','scale'}
    def read(i, dims):
        part = h['accessors'][i]
        view = h['bufferViews'][part['bufferView']]
        assert not (view.keys() & {'byteStride'} or part.get('sparse'))
        kind = {5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[part['componentType']]
        off = 28+hlen+view.get('byteOffset',0)+part.get('byteOffset',0)
        return np.frombuffer(a,kind,part['count']*dims,off)
    triangles = read(p['attributes']['POSITION'],3).reshape(-1,3).astype(float)[read(p['indices'],1).reshape(-1,3)]
    # Uniform spatial buckets restrict barycentric interpolation to actual rendered triangles.
    buckets = {}
    for i, tri in enumerate(triangles):
        x0,x1 = [math.floor(v/2) for v in (min(tri[:,0]), max(tri[:,0]))]
        z0,z1 = [math.floor(v/2) for v in (min(tri[:,2]), max(tri[:,2]))]
        for x in range(x0,x1+1):
            for s in range(z0,z1+1):
                buckets.setdefault((x,s),[]).append(i)
    def sample(x,s):
        hits=[]
        for i in buckets.get((math.floor(x/2),math.floor(s/2)),()):
            a,b,c = triangles[i]
            ux,uz,vx,vz = b[0]-a[0],b[2]-a[2],c[0]-a[0],c[2]-a[2]
            det = ux*vz-uz*vx
            if not det: continue
            qx,qz=x-a[0],s-a[2]
            u,v=(qx*vz-qz*vx)/det,(ux*qz-uz*qx)/det
            if min(u,v,1-u-v)>=-1e-9:
                hits.append(a[1]+u*(b[1]-a[1])+v*(c[1]-a[1]))
        if len(hits)>1 and max(hits)-min(hits)>1e-5:
            raise ValueError("ambiguous terrain height")
        return hits[0] if hits else None
    return sample

fac = obj('viewer/facilities-r7.json')
areas = {f['id']:f['file'] for f in obj('viewer/features-r6.json')['areas']}
terrain = []
for r in fac['facilities']:
    key = r['id'].removeprefix('y7-')
    if key not in [*areas,'west']: continue
    x,h,s = r.get('positionLocal') or r['sourceAnchorLocal']
    w,_,d = r.get('dimensions') or [12,1,2]
    asset = areas.get(key,'overview-R6-A.glb')
    sample = glb_sampler(asset)
    cases=[]
    for name,dx,dz,angle in [('R7中心',0,0,0),('中心同じ・90°',0,0,90),('東3 m',3,0,0),('西3 m',-3,0,0),('北3 m',0,-3,0),('南3 m',0,3,0)]:
        def p(u,v):
            xx,zz=(u,v) if angle==0 else (-v,u)
            return sample(x+dx+xx,s+dz+zz)
        support = [p(u*w/2,v*d/2) for u in [-1,0,1] for v in [-1,1]]
        mid=[p((i+.5)*w/20-w/2,(j+.5)*d/20-d/2) for i in range(20) for j in range(20)]
        # Complete-sample contract: unknown if any sample is missing. No partial volume inferred.
        if None in support or None in mid:
            cases.append({'name':name, 'state':'UNKNOWN'}); continue
        lo,hi=min(mid),max(mid)
        level=(lo+hi)/2
        area=w*d/400
        cases.append(dict(name=name,dx=dx,dz=dz,angle=angle,rangeM=hi-lo,
            directMaxGapM=max(0,h-lo),directMaxBurialM=max(0,hi-h),
            supportMaxShimM=max(support)-min(support),supports=support,
            levelM=level, levelCutM3=sum(max(0,v-level) for v in mid)*area,
            levelFillM3=sum(max(0,level-v) for v in mid)*area,
            cutOnlyAtMinM3=sum(v-lo for v in mid)*area,
            fillOnlyAtMaxM3=sum(hi-v for v in mid)*area))
    terrain.append(dict(id=r['id'],name=r['name'],asset=asset,center=[x,h,s],footprint=[w,d],cases=cases))

bridge = obj('viewer/bridge-r6.json')
profile = list(csv.DictReader(io.StringIO(raw('notes/bridge-r6-profile.csv').decode())))
profiles = [{'s':float(r['station_m']),'ground':float(r['dem_center_m']),
             **{c:float(r[c+'_wood_top_m']) if r[c+'_wood_top_m'] else None for c in 'ABC'}} for r in profile]
# Sensitivity only: straighten the same comparison band to grade-match logged end samples,
# not archaeological localization and not a usable access/structural design.
deck = {}
for c in 'ABC':
    points = [q for q in profiles if q[c] is not None]
    u,v=points[0],points[-1]
    assert v['s'] > u['s']
    dy=v['ground']-u['ground']
    deck[c]=dict(start=u['s'],end=v['s'],gradePct=100*dy/(v['s']-u['s']),
        endResidualOldM=[u[c]-u['ground'],v[c]-v['ground']],
        minUnderDeckM=min(u['ground']+dy*(q['s']-u['s'])/(v['s']-u['s'])-q['ground'] for q in points))
corridors=[]
for n,r in enumerate(obj('notes/bd-corridor-screen.json')['results'],1):
    points=r['points_E_S_H_m']
    s=0
    out=[[0,points[0][2]]]
    segments=[]
    for a,b in zip(points,points[1:]):
        run=math.hypot(b[0]-a[0],b[1]-a[1]);drop=a[2]-b[2]
        assert run>0
        segments.append((100*drop/run,s,s+run,run))
        s+=run
        out.append([s,b[2]])
    steepest=max(segments,key=lambda x:abs(x[0]))
    corridors.append(dict(id=n,points=out,lengthM=s,steepestPct=steepest[0],steepestRangeM=list(steepest[1:3]),
        upslopeEdges=sum(e[0]<0 for e in segments), shortestEdgeM=min(e[3] for e in segments)))

ledger = obj('viewer/records/ledger.json')
rows = ledger['rows'] if 'rows' in ledger else ledger['records']
result=dict(scope='展示用比較・未採用',crs='EPSG:6676',baseZipSha256=BASE,inputs=used,
    terrain=terrain,profiles=profiles,deck=deck,corridors=corridors,legacyRows=rows)
Path(__file__).with_name('data.js').write_text('window.R8_CIVIL='+json.dumps(result,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')

# Viewer placements are overt, opt-in illustrations. Stair origin is the existing R7
# study marker, not a new ground contact measurement. Bridge/drain align to actual
# comparison samples, not archaeological remains or construction plans.
comparisons=[]
def add_case(id,label,boxes,beams):
    comparisons.append(dict(id=id,label='参考・未採用｜'+label,boxes=boxes,beams=beams))
def box(out,x,y,s,w,h,d,c):
    out.append(dict(center=[x,y,s],size=[w,h,d],color=c))
def beam(out,a,b,w,h,c):
    out.append(dict(a=a,b=b,width=w,depth=h,color=c))
for key,label in [('natural','自然地形利用'),('cut','切土整形'),('stop','木段止め'),
                  ('bed','全面地盤支持'),('frame','木架構'),('hybrid','木架構＋局所基礎')]:
    x,y,s=next(r['sourceAnchorLocal'] for r in fac['facilities'] if r['id']=='y7-b1')
    left=x-9*.38889/2
    boxes,beams=[],[]
    def ground(t): return -.28+.32*t+.07*math.sin(2*t)
    for i in range(9):
        t=i*.38889
        top=ground(t)+.04 if key=='natural' else (i+1)*.17395
        box(boxes,left+t+.194445,y+top-.028,s,.38889,.056,1.50,'#8c7754' if key in ('natural','cut') else '#946348')
        if key in ('cut','stop','bed'):
            low=ground(t); h=max(.04,top-.06-low)
            box(boxes,left+t+.194445,y+low+h/2,s,.38889,h,1.5,'#a89c77')
    if key in ('frame','hybrid'):
        for sd in [-.52,.52]:
            beam(beams,[left,y-.09,s+sd],[left+9*.38889,y+.42*9*.38889-.09,s+sd],.18,.19,'#684d38')
            for t in [.33,1.75,3.12]:
                low=ground(t);top=.42*t-.09
                base=.13 if key=='hybrid' else 0
                if base:
                    box(boxes,left+t,y+low+base/2,s+sd,.29,base,.29,'#8b8b7c')
                box(boxes,left+t,y+(low+base+top)/2,s+sd,.14,top-low-base,.16,'#875a3e')
    add_case('stair-'+key,'B1 '+label+'（模式地盤）',boxes,beams)
for key in 'ABC':
    d=deck[key]
    def get(s):
        j=next(i for i,p in enumerate(profiles) if p['s']==s)
        row=profile[j]
        return [float(row['east_local_m']),float(row['dem_center_m']),float(row['south_local_m'])]
    a,b=get(d['start']),get(d['end'])
    beams=[]
    # Axis oriented and continuously posed, deck half-width only as comparison.
    length=math.hypot(b[0]-a[0],b[2]-a[2]); scale=[(b[2]-a[2])/length, -(b[0]-a[0])/length]
    def shifted(p,offset):
        return [p[0]+offset*scale[0],p[1]-.09,p[2]+offset*scale[1]]
    beam(beams,shifted(a,0),shifted(b,0),1.20,.18,'#92704a')
    for off in [-.43,.43]:
        q,r=shifted(a,off),shifted(b,off)
        q[1]-=.16; r[1]-=.16
        beam(beams,q,r,.18,.20,'#6f4f39')
    add_case('bridge-'+key.lower(),f'橋面 {key}端点合わせ（干渉残）',[],beams)
points=obj('notes/bd-corridor-screen.json')['results'][0]['points_E_S_H_m']
for key,label in [('plain','素掘り'),('part','部分石張りB'),('all','全面石張り'),('wood','木補強'),
                  ('drop','段差・減勢'),('out','流末保護'),('natural','自然地形利用')]:
    beams,boxes=[],[]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        c='#9a804c'
        if key=='part' and i>=(len(points)-1)//2 or key=='all':
            c='#89877c'
        if key=='wood' and i%3==0: c='#8e6547'
        if key in ('drop','out') and i==len(points)-2: c='#777b70'
        beam(beams,[a[0],a[2]+.025,a[1]],[b[0],b[2]+.025,b[1]],.19,.035,c)
        if key=='drop' and i%5==0:
            box(boxes,a[0],a[2]+.065,a[1],.24,.10,.29,'#848477')
    if key=='out':
        x,s,y=points[-1];box(boxes,x,y+.02,s,.37,.06,.44,'#848477')
    add_case('drain-'+key,'排水 '+label+'（既存探索線・候補1）',boxes,beams)
Path(__file__).with_name('viewer-comparisons.json').write_text(json.dumps(dict(status='comparison only',comparisons=comparisons),ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')

rows8=[]
def out(fid, metric, value, unit, status, case, basis):
    rows8.append(dict(facility_id=fid, metric=metric, value=value, unit=unit,
                      status=status, case=case, evidence_basis=basis))
for t in terrain:
    for c in t['cases']:
        for k, unit in [('rangeM','m'),('directMaxGapM','m'),('directMaxBurialM','m'),('supportMaxShimM','m'),
                    ('cutOnlyAtMinM3','m³'),('fillOnlyAtMaxM3','m³'),('levelCutM3','m³'),('levelFillM3','m³')]:
            out(t['id'],k,c.get(k),unit,'研究比較・未採用' if k in c else 'UNKNOWN',
                c['name'],t['asset']+'；形状寸法はR7比較平面、地表は三角面')
    out(t['id'],'fullPlatformVolume',None,'m³','UNKNOWN','全面造成','敷地・法面の調査未確定')
for case, row in deck.items():
    for k, unit in [('gradePct','%'),('minUnderDeckM','m')]:
        out('y7-bridge',k,row[k],unit,'研究比較・未採用',case,'R6比較断面測点CSV・端部高を結ぶ線')
    out('y7-bridge','approachCutOrFill',None,'m³','UNKNOWN',case,'支点・取付通路・橋台位置未確定')
for row in corridors:
    for k,unit in [('lengthM','m'),('steepestPct','%'),('upslopeEdges','区間')]:
        out('y7-drain',k,row[k],unit,'研究比較・未採用',row['id'],'R7 DEM探索折線・候補')
out('y7-drain','capacity',None,'m³/s','UNKNOWN','全案','流量・断面・土質・放流先未確定')
for key in ['natural','cut','stop','bed','frame','hybrid']:
    out('y7-b1','constructionVolume',None,'m³','UNKNOWN',key,'地盤は模式のみ')
    out('y7-b1','constructionLabour',None,'人日','UNKNOWN',key,'施工条件・通行頻度・材料未確定')
with Path(__file__).with_name('quantities.csv').open('w',newline='',encoding='utf-8-sig') as dst:
    w=csv.DictWriter(dst,fieldnames=rows8[0],lineterminator="\n");w.writeheader();w.writerows(rows8)
