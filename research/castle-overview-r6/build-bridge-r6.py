#!/usr/bin/env python3
"""R6 AY. Geometry reference only; replays on exact R5 honmaru-A.glb. Python stdlib."""
import argparse,csv,hashlib,json,math,struct
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('r5_honmaru_glb',type=Path)
parser.add_argument('out',type=Path)
args=parser.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
data=args.r5_honmaru_glb.read_bytes()
jlen,jtype=struct.unpack_from('<II',data,12)
meta=json.loads(data[20:20+jlen]); off=28+jlen
assert jtype==0x4E4F534A and data[:4]==b'glTF'
assert meta['accessors'][0]['count']==72000 and meta['accessors'][3]['count']==428766
assert meta['nodes'][0]=={'name':'Honmaru-Ninomaru A dem excerpt','mesh':0}
assert meta['bufferViews'][0]['byteOffset']==0
P=tuple(struct.iter_unpack('<fff',data[off:off+72000*12]))
X,Z,W,H=-109.5,-154.5,300,240
assert all((p[0],p[2])==(X+i%W,Z+i//W) for i,p in enumerate(P))
I=list(struct.iter_unpack('<I',data[off+meta['bufferViews'][3]['byteOffset']:off+meta['bufferViews'][3]['byteOffset']+428766*4]))
assert all(tuple(v[0] for v in I[(j*(W-1)+i)*6:(j*(W-1)+i)*6+6])==(a,a+W,a+1,a+1,a+W,a+W+1) for j in range(H-1) for i in range(W-1) for a in [j*W+i])

def elev(x,z):
    ix,iz=math.floor(x-X),math.floor(z-Z)
    if not (0<=ix<W-1 and 0<=iz<H-1):
        raise ValueError(f'no DEM sample {x,z}')
    u,v=x-X-ix,z-Z-iz
    k=iz*W+ix
    a,b,c,d=(P[i][1] for i in (k,k+1,k+W,k+W+1))
    return a+u*(b-a)+v*(c-a) if u+v<=1 else d+(1-u)*(c-d)+(1-v)*(b-d)

# Rounded scene offsets from a present-day reference; not a topographic survey.
A=(171.39,-30.71); B=(188.02,-41.14)
L=math.dist(A,B); U=tuple((b-a)/L for a,b in zip(A,B)); V=(-U[1],U[0])
YAW=-math.atan2(U[1],U[0])
def xz(s,t=0.0):return tuple(A[i]+s*U[i]+t*V[i] for i in range(2))
def point(s,h,t=0.0):
    x,z=xz(s,t)
    return [round(m,5) for m in (x,h,z)]
def ground(s,t=0.0):return elev(*xz(s,t))
def span(a,b,step=.125):
    n=max(1,math.ceil((b-a)/step))
    return [a+(b-a)*i/n for i in range(n+1)]
def r(x):return round(x,5)

def surface(a,b,w,color,role):
    stations=span(a,b,.25)
    pos=[point(s,ground(s,t)+.025,t) for s in stations for t in (-w/2,0,w/2)]
    idx=[]
    for i in range(len(stations)-1):
        for j in range(2):
            k=i*3+j
            idx.extend((k,k+1,k+3,k+1,k+4,k+3))
    return {'positions':pos,'indices':idx,'color':color,'role':role}

def model(id, label, S, E, sd, width, supports, pads=False):
    palette={'deck':'#bd8c56','beam':'#60402b','trestle':'#68442e','rail':'#aa7a4d','pad':'#998c79'}
    stations=span(S,E)
    trans=span(-width/2,width/2)
    deckH=max(ground(s,t) for s in stations for t in trans)+.61
    boxes=[]
    surf=[]
    def box(s,h,t,dx,dy,dz,role):
        boxes.append({'center':point(s,h,t),'size':[r(q) for q in (dx,dy,dz)],'yaw':r(YAW),'pitch':0,'color':palette[role],'role':role})
    boards=math.ceil((E-S)/.53)
    for i in range(boards):
        dx=(E-S)/boards
        box(S+(i+.5)*dx,deckH-.06,0,dx-.011,.12,width,'deck')
    for t in (-width*.32,width*.32):
        box((S+E)/2,deckH-.265,t,E-S,.29,.23,'beam')
    # Generic edge guards for display only, not an assertion of historic railings.
    for t in (-width/2+.035,width/2-.035):
        box((S+E)/2,deckH+.73,t,E-S,.08,.075,'rail')
        for s in span(S+.12,E-.12,2.0):box(s,deckH+.355,t,.075,.71,.075,'rail')
    small_pad_cut,small_pad_fill=0.,0.
    footing=[]
    for s in supports:
        cap_y=deckH-.41
        box(s,cap_y-.08,0,.31,.16,width-.15,'trestle')
        for t in (-width*.32,width*.32):
            base_width=.45 if pads and s in (supports[0],supports[-1]) else .24
            top=cap_y-.16
            offsets=span(-base_width/2,base_width/2,.05)
            sample=[ground(s+i,t+j) for i in offsets for j in offsets]
            g0=ground(s,t)
            uses_pad=base_width>.24
            if uses_pad:
                levels=[ground(s-u+base_width*(i+.5)/10,t-u+base_width*(j+.5)/10) for u in [base_width/2] for i in range(10) for j in range(10)]
                k=base_width**2/len(levels)
                small_pad_cut+=sum(max(v-g0,0) for v in levels)*k
                small_pad_fill+=sum(max(g0-v,0) for v in levels)*k
                box(s,g0+.075,t,base_width,.15,base_width,'pad')
            else:
                # Visual footing footprint spans DEM slope; no verified ground contact.
                box(s,g0,t,base_width,.15,base_width,'pad')
            bottom=g0+(.15 if uses_pad else .075)
            if top-bottom>.04:box(s,(top+bottom)/2,t,.16,top-bottom,.16,'trestle')
            footing.append({'stationM':r(s),'xyzAtCenterDEM':point(s,g0,t),'footingWidthM':base_width,'cutFillFootprintModelled':uses_pad,'demVariationAcrossFootprintM':r(max(sample)-min(sample)),'bottomOfBaseToGroundRangeM':[r((g0 if uses_pad else g0-.075)-max(sample)),r((g0 if uses_pad else g0-.075)-min(sample))]})
    for a,b in [(0,S),(E,L)]:
        if b-a>1e-6:surf.append(surface(a,b,width,'#dab68b','dem-draped reference ribbon; no grading'))
    top_diff=[deckH-ground(i) for i in (S,E)]
    diffs=[deckH-.41-ground(s,t) for s in stations for t in trans]
    historic='Reference-only: no historic bridge coordinates, dimensions, railing or capacity asserted.'
    return {'id':id,'label':label,'boxes':boxes,'surfaces':surf,'metrics':{
         'modelStatus':historic,'totalComparisonAxisM':r(L),'modelWoodRunM':r(E-S),'woodRangeStationM':[r(S),r(E)],'assumedWidthM':width,
         'woodDeckElevationM':r(deckH),'woodDeckGradePct':0,'deckToExistingR5CenterlineAtEndsM':[r(t) for t in top_diff],
         'assumedRailClearHorizontalWidthM':r(width-.145),'minBeamUndersideToDEMWithinDeckFootprintM':r(min(diffs)),
         'crossingEndpointDEMElevM':[r(ground(0)),r(ground(L))],
         'axisEndpointDEMDeltaM':r(ground(L)-ground(0)),
         'axisEndpointDEMMeanGradePct':r(100*(ground(L)-ground(0))/L),
         'largestSpacingBetweenTrestlesM':r(max(b-a for a,b in zip(supports,supports[1:]))),
         'groundContact':'Isolated hypothetical shoes, DEM center/footprint residual only. Bearing, overturning and uplift unverified.',
         'supportPath':'deck planks -> twin longitudinal beams -> transverse caps -> post pairs -> pads -> ground (concept only)',
         'footing':footing,'footingSeatingEstimateCutM3':r(small_pad_cut) if pads else None,'footingSeatingEstimateFillM3':r(small_pad_fill) if pads else None,
         'gradingScope':'DEM unmodified in all variants; C hypothetical small-pad seating only, 10x10 midpoint integration per pad; ramps, abutment volume and interference not solved.',
         'clearanceWarning':'Spacing/grade are geometry observations, not structural verification; threshold from the R5 DEM is an unresolved step, no accessible route claim.',
         'maintenanceNote':'Planks/rails individually depicted; joinery, removable connections and maintenance access not verified.',
         'moat':'No fill across moat and no change to underlying mesh; support footprints are visual trial, open channel not certified.'}}

v=[
 model('A','土橋候補＋短い木橋',0,7.6,0,1.20,[.22,4.2,7.38]),
 model('B','木橋主体',0,L,0,1.45,[.22,5.0,9.8,14.6,L-.22]),
 model('C','地形・橋台（比較用受け）＋木橋',.65,L-.85,0,1.55,[.88,6.1,12.8,L-1.08],True)
]
out={'schemaVersion':1,'axis':['site-east-m','elevation-m','site-south-m'],'crs':'EPSG:6676','localOriginEN':[44862.121277226666,-93478.07235405142],
'center':point(L/2,580.1),'camera':[[159,592,-13],point(L/2,580.1)],'modelStatus':'reference-only',
'geometryNotice':'現況DEMに重ねる仮配置。史料比定・現地測量・構造・地盤・通行の確認ではありません。',
'locationStatus':'Official unscaled visitor map p.5 bridges cross-checked with the present-day OSM way; placement is not georeferencing of the map or evidence of historical support geometry.',
'terrain':{'file':args.r5_honmaru_glb.name,'sha256':hashlib.sha256(data).hexdigest(),'interpolation':'piecewise linear using actual glTF triangle diagonal (x+z local fractions <=1)','stationSampleMaxSpacingM':.125},
'sources':[{'url':'https://www.city.mishima.shizuoka.jp/uploaded/attachment/1069.pdf#page=5','status':'unscaled municipal visitor map; distinguishes both bridges'},
{'url':'https://www.city.mishima.shizuoka.jp/page/1301.html','status':'municipal excavation/park synthesis; four-post findings at other sites are not transferred'},
{'url':'https://www.city.mishima.shizuoka.jp/page/2118.html','status':'municipal 2015–16 modern reconstruction records; not historical deck level'},
{'url':'https://www.openstreetmap.org/way/455274619','status':'present-day centerline reference only; approximate offset anchors, field precision unknown','attribution':'© OpenStreetMap contributors','license':'https://www.openstreetmap.org/copyright'}],
'anchorsScene':[point(s,ground(s)) for s in (0,L)],'historicalSurveyStatus':'UNKNOWN: no georeferenced original excavation plan/benchmarks; approach and crossing verification on hold',
'rejected':[{'id':'D','reason':'All-earth fill across entire width would obscure the moat and is unsupported by the traced evidence; R5 rejection retained.'}],
'variants':v}
(args.out/'bridge-r6.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with (args.out/'bridge-r6-profile.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f);writer.writerow(('station_m','east_local_m','south_local_m','dem_left_0.75_m','dem_center_m','dem_right_0.75_m','A_wood_top_m','B_wood_top_m','C_wood_top_m'))
    for s in span(0,L):
        writer.writerow([r(s),*map(r,xz(s)),*(r(ground(s,t)) for t in (-.75,0,.75)),*(b['metrics']['woodDeckElevationM'] if b['metrics']['woodRangeStationM'][0]-1e-5<=s<=b['metrics']['woodRangeStationM'][1]+1e-5 else '' for b in v)])
print(json.dumps({q['id']:{'boxes':len(q['boxes']),'surfaces':len(q['surfaces']),**{k:q['metrics'][k] for k in ['totalComparisonAxisM','modelWoodRunM','assumedWidthM','deckToExistingR5CenterlineAtEndsM','minBeamUndersideToDEMWithinDeckFootprintM','footingSeatingEstimateCutM3','footingSeatingEstimateFillM3']}} for q in v},ensure_ascii=False,indent=2))
