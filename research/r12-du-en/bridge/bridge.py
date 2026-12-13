#!/usr/bin/env python3
"""R12 local E,Y,S bridge comparison and editable deck / independent bed / bank model."""
import argparse,csv,hashlib,json,math,struct,html
from pathlib import Path
from terrain import Terrain,ORIGIN,PIN,clip,area
P=argparse.ArgumentParser()
P.add_argument('dem',type=Path)
P.add_argument('r11',type=Path,help='R11 design directory with fixed candidates.json')
P.add_argument('parameters',type=Path)
P.add_argument('out',type=Path)
R11_HASH='d9f2c1656dcc6e5d01bab3caca6342a9da760368293531c9f29edcc797905275'
EPS=1e-7
FACES=[[0,1,2,3],[4,7,6,5],[0,4,5,1],[1,5,6,2],[2,6,7,3],[3,7,4,0]]
def dump(o,p): p.write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def plane(v):
    x,y,z=v[0]; a,b,c=v[1]; d,e,f=v[3]
    det=(a-x)*(f-z)-(d-x)*(c-z)
    if abs(det)<EPS: raise ValueError('degenerate footprint')
    de=((b-y)*(f-z)-(e-y)*(c-z))/det; ds=((e-y)*(a-x)-(b-y)*(d-x))/det
    return lambda X,S:y+de*(X-x)+ds*(S-z)
def polygon(v):return [(x,z) for x,_,z in v[:4]]
def heightrow(t,f,station,lower,upper,extra=()):
    E,S=f(station,0); u,v=[b-a for a,b in zip((E,S),f(station,1))]
    q=[lower,upper,*(float(a) for a in extra if lower<a<upper)]
    for init,k in ((E-t.x,u),(S-t.s,v),(E+S-t.x-t.s,u+v)):
        if abs(k)<EPS: continue
        ends=sorted([init+k*lower,init+k*upper])
        q.extend((line-init)/k for line in range(math.ceil(ends[0]),math.floor(ends[1])+1) if lower+EPS<(line-init)/k<upper-EPS)
    unique=[]
    for x in sorted(q):
        if not unique or x-unique[-1]>EPS: unique.append(x)
    return [[x,*f(station,x),t.interp(*f(station,x))] for x in unique]
def exact_amount(t,p,height):
    def integ(poly,d):
        if len(poly)<3:return 0
        a=poly[0]
        return sum(area([a,b,c])*(d(*a)+d(*b)+d(*c))/3 for b,c in zip(poly[1:],poly[2:]))
    def signed(poly,d,sign):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            x,y=sign*d(*a),sign*d(*b)
            if x>=0:out.append(a)
            if (x>=0)!=(y>=0):out.append(tuple(a1+x/(x-y)*(b1-a1) for a1,b1 in zip(a,b)))
        return out
    rows=[]
    for i in range(math.floor(min(x for x,_ in p)-t.x),math.ceil(max(x for x,_ in p)-t.x)):
      for j in range(math.floor(min(y for _,y in p)-t.s),math.ceil(max(y for _,y in p)-t.s)):
        x,y=t.x+i,t.s+j
        for tri in ([(x,y),(x+1,y),(x,y+1)],[(x+1,y),(x+1,y+1),(x,y+1)]):
            c=clip(p,tri)
            if area(c)<1e-12:continue
            delta=lambda X,S:height(X,S)-t.interp(X,S)
            cut=signed(c,delta,-1);fill=signed(c,delta,1)
            rows.append((area(c),-integ(cut,delta),integ(fill,delta)))
    cover,cut,fill=map(sum,zip(*rows))
    if not math.isclose(cover,area(p),abs_tol=1e-7):raise ValueError('footprint coverage')
    return dict(footprintM2=cover,cutM3=max(0,cut),fillM3=max(0,fill),balanceM3=fill-cut)
def build(t,old,params,source_sha):
    anchors=params['frame']['axisAnchorsE_S']
    if anchors!=[[171.39,-30.71],[177.81044,-34.73677]]:
        raise ValueError('R11 comparison axes mismatch')
    if params['commonStationsM']!=[-1.95,9.5]:
        raise ValueError('common comparison station mismatch')
    if [m['id'] for m in old]!=['BR-A','BR-B','BR-C']:
        raise ValueError('missing or reordered R11 candidates')
    a,b=anchors;mag=math.dist(a,b);u=((b[0]-a[0])/mag,(b[1]-a[1])/mag);l=(-u[1],u[0])
    def f(s,q):return a[0]+u[0]*s+l[0]*q,a[1]+u[1]*s+l[1]*q
    def xy(p):
        x,s=p[0]-a[0],p[1]-a[1]
        return x*u[0]+s*u[1],x*l[0]+s*l[1]
    def qpoly(m,n,y,z):return [f(m,y),f(n,y),f(n,z),f(m,z)]
    m=params['D'];start,stop=m['spanM'];center=m['offsetM'];width=m['widthM'];d=m['deckDepthM'];g=m['girderDepthM'];gw=m['girderWidthM'];gg=[center+v*width for v in (-.29,.29)]
    if not (stop>start and width>0 and 0<d<.5 and 0<g<.7 and 0<gw<.5 and m['minimumTimberM']>0): raise ValueError('invalid D params')
    def slope(z1,z2):
        return lambda X,S:z1+(z2-z1)*(xy((X,S))[0]-start)/(stop-start)
    def part(name,mat,foot,bottom,top):
        V=[[x,fn(x,s),s] for fn in (bottom,top) for x,s in foot]
        thick=[V[i+4][1]-V[i][1] for i in range(4)]
        if min(thick)<=EPS:raise ValueError('invalid thickness '+name)
        return dict(id='BR-D-'+name,name=name,material=mat,vertices=V,faces=FACES,volumeM3=area(foot)*sum(thick)/4)
    deckpoly=qpoly(start,stop,center-width/2,center+width/2)
    gpoly=[qpoly(start,stop,q-gw/2,q+gw/2) for q in gg]
    z1,z2=m['trialDeckEndY'];req=m['minimumTimberM']
    z=slope(z1,z2)
    def timbers(z):
        return [(deckpoly,lambda x,s:z(x,s)-d)]+[(p,lambda x,s:z(x,s)-d-g) for p in gpoly]
    trial=min(t.region(p,h)['deltaMinM'] for p,h in timbers(z)); lift=max(0,req-trial)+m['clearanceMarginM']
    z=slope(z1+lift,z2+lift)
    parts=[part('deck','wood',deckpoly,lambda e,s:z(e,s)-d,z)]
    for i,p in enumerate(gpoly,1):parts.append(part('girder'+str(i),'wood',p,lambda e,s:z(e,s)-d-g,lambda e,s:z(e,s)-d))
    beds=[]
    crossing_half=m['bearingHalfLengthM']; stationInset=m['bearingInsetM']
    for end,at in [('W',start+stationInset),('E',stop-stationInset)]:
        for i,q in enumerate(gg,1):
            bw=m['bearingWidthM']
            p=qpoly(at-crossing_half,at+crossing_half,q-bw/2,q+bw/2)
            footing=-t.region(p)['deltaMaxM']-m['bedCutMarginM']
            ground_floor=lambda e,s:footing
            crown=lambda e,s:z(e,s)-d-g
            partName='bearing'+end+str(i)+'-stone'
            parts.append(part(partName,'stone',p,ground_floor,crown))
            soils=exact_amount(t,p,ground_floor)
            beds.append(dict(id='D-BED-'+end+str(i),part=partName,kind='hypothetical levelling cut',planeY=footing,polygonES=p,
                             groundBeforeRangeM=t.region(p,ground_floor),earthworks=soils,
                             hypothesis='all footprint intended to meet a flat excavation plane; capacity, lateral restraint and baseline terrain point contact not proved'))
    slopes=[]; civil=[]
    S_sections=params['commonStationsM']
    for end,sta,portal in [('W',start,S_sections[0]),('E',stop,S_sections[1])]:
        if (end=='W' and portal>=sta) or (end=='E' and portal<=sta):raise ValueError('banks not outside span')
        edge=heightrow(t,f,portal,center-width/2,center+width/2)
        zg=[r[3] for r in edge];outer=(min(zg)+max(zg))/2
        inner=z(*f(sta,center))
        H=lambda x,s:outer+(inner-outer)*(xy((x,s))[0]-portal)/(sta-portal)
        p=qpoly(min(sta,portal),max(sta,portal),center-width/2,center+width/2)
        # A thin visualization envelope, not a claimed fill/stone thickness.
        civil.append(part('virtual-bank-'+end,'terrain_hypothesis',p,lambda x,s:H(x,s)-.02,H))
        levels=t.region(p)
        options={key:exact_amount(t,p,surf) for key,surf in
                 [('no_work',t.interp),('cut_only',lambda x,s:-levels['deltaMaxM']),('fill_only',lambda x,s:-levels['deltaMinM']),('combined_transition',H)]}
        options['no_work']['limitation']='bridge ends at deck edges: no designed continuous bank surface'
        options['cut_only']['limitation']='bench at lowest ground, not constrained to match deck'
        options['fill_only']['limitation']='bench at highest ground, not constrained to match deck'
        options['combined_transition']['limitation']='planar tie, no toe, batter, drainage capacity, erosion or outfall model'
        hi0,hi1=-levels['deltaMinM'],-levels['deltaMaxM']
        options['cut_only']['deckEndResidualM']=inner-hi1
        options['fill_only']['deckEndResidualM']=inner-hi0
        options['combined_transition']['deckEndResidualM']=0
        downhill='away_from_span' if inner>outer else 'towards_span' if inner<outer else 'flat'
        slopes.append(dict(id='D-BANK-'+end,station=sta,portalStation=portal,outerY=outer,innerY=inner,gradePct=(inner-outer)/(sta-portal)*100,
                           runoffAlongPlane=downhill,runoffOutfall='UNKNOWN',polygonES=p,options=options))
    cands=[]
    for r11 in old:
        c=dict(id=r11['id'],title=r11['title'],parts=r11['parts'],width=r11['width'],q=r11['offset'],portals=[xy((p['e'],p['s']))[0] for p in r11['portals']],
               spanM=r11['metrics']['spanM'],spanGradePct=r11['metrics']['spanGradePct'],nativeR11=r11['metrics']['portalsWorstOffsetM'],
               namedApproachGradePct=r11['metrics']['rampGradePct'],banks=[],beds=[],civilParts=[],
               r11CentreProxyBySeat={w['part']:w['seatTopGapM'] for w in r11['footprintWitnesses'] if w['type']=='pad-and-seat'})
        cands.append(c)
    cands.append(dict(id='BR-D',title='D B軸・木部離隔・独立座・別造成',parts=parts,width=width,q=center,portals=S_sections,
            spanM=stop-start,spanGradePct=(z2-z1)/(stop-start)*100,namedApproachGradePct=[p['gradePct'] for p in slopes],
            nativeR11=None,banks=slopes,beds=beds,civilParts=civil,trialWoodClearanceM=trial,appliedTimberLiftM=lift))
    aq=min(c['q']-c['width']/2 for c in cands);bq=max(c['q']+c['width']/2 for c in cands)
    truth=[]
    common_ids=['WEST-COMMON','EAST-COMMON']
    for id,s in zip(common_ids,S_sections):
        truth.append(dict(id=id,station=s,ground=heightrow(t,f,s,aq,bq)))
    for cand in cands:
        ps=cand['parts']; qa,qb=cand['q']-cand['width']/2,cand['q']+cand['width']/2
        spanParts=[p for p in ps if p['name']=='deck' or p['name'].startswith('girder')]
        approachParts=[p for p in ps if p['name'].startswith('approach')]
        routeParts=[p for p in spanParts if p['name']=='deck']+approachParts
        def section(id,s):
            present=None; name=None
            for p in routeParts:
                ss=[xy(z)[0] for z in polygon(p['vertices'])]
                if min(ss)-EPS<=s<=max(ss)+EPS:
                    present=plane(p['vertices'][4:]); name=p['name'];break
            if present is None:
                for bk in cand['banks']:
                    if min(bk['station'],bk['portalStation'])-EPS<=s<=max(bk['station'],bk['portalStation'])+EPS:
                        h=bk['outerY']+(bk['innerY']-bk['outerY'])*(s-bk['portalStation'])/(bk['station']-bk['portalStation'])
                        present=lambda _e,_s:h; name=bk['id'];break
            rows=heightrow(t,f,s,aq,bq,(qa,qb,0))
            inner=[r for r in rows if qa-EPS<=r[0]<=qb+EPS];surface=[[r[0],present(r[1],r[2])] for r in inner] if present else []
            delta=[v[1]-g[3] for v,g in zip(surface,inner)]
            return dict(id=id,station=s,ground=rows,surface=surface,component=name,
                        crossfall=None if present is None else (surface[-1][1]-surface[0][1])/(qb-qa),
                        signedDeltaMinM=min(delta) if delta else None,signedDeltaMaxM=max(delta) if delta else None,worstStepM=max(map(abs,delta)) if delta else None,
                        status='NO_CROSSING_SURFACE' if not delta else 'HYPOTHETICAL_BANK_SURFACE' if name.startswith('D-BANK') else 'TIMBER_SURFACE')
        sections=[section(i,s) for i,s in zip(common_ids,S_sections)]
        native=[section('WEST-NATIVE',cand['portals'][0]),section('EAST-NATIVE',cand['portals'][1])]
        wood=[]
        for p in ps:
            if p['material']=='wood':
                ft=polygon(p['vertices']); hr=plane(p['vertices'])
                rr=t.region(ft,hr)
                wood.append(dict(part=p['name'],clearanceMinM=rr['deltaMinM'],clearanceMaxM=rr['deltaMaxM'],footprintM2=rr['areaM2'],
                                 kind='designed_support_post' if p['name'].endswith('-post') else 'timber_superstructure'))
        seats=[]
        for st in [p for p in ps if p['material']=='stone']:
            name=st['name'].removesuffix('-stone')
            post=next((p for p in ps if p['name']==name+'-post'),None)
            deck=next((p for p in ps if p['name']==('approach-low' if name.startswith('rampA') else 'approach-high' if name.startswith('rampB') else
                         'girder'+name[-1])),None)
            if not deck:raise ValueError('bearing relation missing '+name)
            f0=polygon(st['vertices']); gd=t.region(f0,plane(st['vertices']))
            own=plane(st['vertices'][4:]); woodbottom=plane(deck['vertices'])
            # Convex footprints in consistent winding. Probe lower and upper contact separately.
            poly=clip(f0,polygon(deck['vertices'])); ap=area(poly)
            top_to_wood=[woodbottom(*v)-own(*v) for v in poly] if ap>EPS else []
            crown_intr=max(0,-min(top_to_wood)) if top_to_wood else 0
            exact_contact=ap if not post and top_to_wood and max(map(abs,top_to_wood))<EPS else 0
            if post:
                ppost=polygon(post['vertices']); pc=clip(ppost,polygon(deck['vertices'])); post_top=plane(post['vertices'][4:]);post_bottom=plane(post['vertices'])
                pt=[woodbottom(*v)-post_top(*v) for v in pc]; pb=[post_bottom(*v)-own(*v) for v in ppost]
                lower_contact=area(clip(ppost,f0)) if max(map(abs,pb))<EPS else 0
                upper_contact=area(pc) if pt and max(map(abs,pt))<EPS else 0
                post_intr=max(0,-min(pt)) if pt else 0
            else:
                pt=[];lower_contact=upper_contact=post_intr=0
            cent=[sum(v[k] for v in f0)/4 for k in (0,1)]
            seats.append(dict(id=st['id'],part=name,bearable=deck['id'],centreEPSG6676=[ORIGIN[0]+cent[0],ORIGIN[1]-cent[1]],
                              footprintM2=area(f0),groundBottomSignedRangeM=[gd['deltaMinM'],gd['deltaMaxM']],
                              maxUnintendedGroundPenetrationM=0 if cand['id']=='BR-D' else max(0,-gd['deltaMinM']),
                              maxPlannedEmbedmentM=max(0,-gd['deltaMinM']) if cand['id']=='BR-D' else 0,
                              seatToWoodGapM=[min(top_to_wood),max(top_to_wood)] if top_to_wood else None,seatToWoodProjectionM2=ap,
                              r11CentreGapProxyM=cand.get('r11CentreProxyBySeat',{}).get(st['name']),
                              maxSeatCrownInterferenceM=crown_intr,maxPostCapInterferenceM=post_intr,
                              maxSeatOrPostInterferenceM=max(crown_intr,post_intr),
                              directCrownContactM2=exact_contact,postLowerContactM2=lower_contact,postUpperContactM2=upper_contact,
                              baselineGroundFullContactM2=area(f0) if abs(gd['deltaMinM'])<EPS and abs(gd['deltaMaxM'])<EPS else 0,
                              baselineGroundContactMethod='full planar equivalence only; partial area not asserted',
                              hypotheticalPreparedSoilBedContactM2=area(f0) if cand['id']=='BR-D' else None,
                              horizontalRestraint='UNKNOWN',groundBearing='UNKNOWN',note='isolated geometric contact test, no bearing strength or safety'))
        X=[s['worstStepM'] for s in sections if s['worstStepM'] is not None]; Y=[s['worstStepM'] for s in native]
        minsuper=min(r['clearanceMinM'] for r in wood if r['kind']=='timber_superstructure')
        minall=min(r['clearanceMinM'] for r in wood)
        maxintr=max(r['maxSeatOrPostInterferenceM'] for r in seats)
        maxcrown=max(r['maxSeatCrownInterferenceM'] for r in seats)
        maxpost=max(r['maxPostCapInterferenceM'] for r in seats)
        td=params['studyThresholds']
        signs=[v for s in native for v in (s['signedDeltaMinM'],s['signedDeltaMaxM']) if v is not None]
        if cand['id'] in ('BR-B','BR-C'):
            h0=-td['stepM']-min(signs);h1=td['stepM']-max(signs);h2=td['timberM']-minsuper
            cand['uniformVerticalSensitivity']={'endpointAllowedLiftM':[h0,h1],'woodRequiredLiftM':h2,
                                                'overlaps':max(h0,h2)<=h1,
                                                'scope':'native endpoints, fixed XY/profile, timber superstructure only, excludes bearing/member changes'}
        else: cand['uniformVerticalSensitivity']=None
        direct=sum(r['directCrownContactM2'] for r in seats)
        cand.update(sections=sections,nativeSections=native,seats=seats,wood=wood,
                    metrics=dict(spanM=cand['spanM'],spanGradePct=cand['spanGradePct'],approachGradePct=cand['namedApproachGradePct'],
                    nativeWorstStepM=max(Y) if all(y is not None for y in Y) else None,oldR11ComparisonM=cand['nativeR11'],
                    commonWorstStepM=max(X) if len(X)==2 else None,commonValidEndCount=len(X),minWoodM=minsuper,minWoodIncludingPostsM=minall,
                    maxWoodPenetrationM=max(0,-minall),maxPadInterferenceM=maxintr,padInterferenceCount=sum(r['maxSeatOrPostInterferenceM']>EPS for r in seats),
                    maxCrownInterferenceM=maxcrown,maxPostCapInterferenceM=maxpost,
                    crownInterferenceCount=sum(r['maxSeatCrownInterferenceM']>EPS for r in seats),
                    postCapInterferenceCount=sum(r['maxPostCapInterferenceM']>EPS for r in seats),
                    r11CentreProxyInterferenceCount=sum(r['r11CentreGapProxyM'] is not None and r['r11CentreGapProxyM']<-EPS for r in seats) if cand['id']!='BR-D' else None,
                    nativeEndpointStudy='PASS' if max(Y)<=td['stepM'] else 'FAIL',
                    commonEndpointStudy='PARTIAL' if len(X)<2 else ('PASS' if max(X)<=td['stepM'] else 'FAIL'),
                    woodClearanceStudy='PASS' if minsuper>=td['timberM'] else 'FAIL',
                    crownAndCapStudy='PASS' if maxintr<=EPS else 'FAIL',
                    approachGradeStudy='PASS' if max(map(abs,cand['namedApproachGradePct']))<=td['gradePct'] else 'FAIL',
                    directBearingM2=direct,structural='UNKNOWN',connection='UNKNOWN',fieldAdoption='HOLD'))
    return dict(schema='r12-bridge-comparison.v1',terrainSha256=PIN,originEN=ORIGIN,axes='EYS',units='m',epsg=6676,r11CandidateSha256=source_sha,
                axis=dict(origin=a,unit=u,lateral=l),commonSections=truth,candidates=cands,geometryMarginM=EPS,
                controls=dict(stepToleranceM=params['studyThresholds']['stepM'],timberClearanceM=params['studyThresholds']['timberM'],maxGradePct=params['studyThresholds']['gradePct']),
                disclaimer='Geometry on fixed 1 m TIN, not survey precision or construction safety. D bank and bed are separate hypothetical layers. All field adoption HOLD.')
def obj(c):
    h=['# Axis E Y S in m; research candidate, not for construction']; i=1
    for p in c['parts']:
        h+=['o '+p['id']]+['v '+' '.join(f'{x:.9f}' for x in a) for a in p['vertices']]+['f '+' '.join(str(k+i) for k in face) for face in p['faces']]
        i+=len(p['vertices'])
    return '\n'.join(h)+'\n'
def glb(c):
    def align(b,pad=b'\0'):return b+pad*((-len(b))%4)
    raw=b''; v=[]; acc=[];mesh=[];nodes=[]
    for p in c['parts']:
        vs=p['vertices'];fs=[f[i] for f in p['faces'] for i in (0,1,2,0,2,3)]
        v.append(dict(buffer=0,byteOffset=len(raw),byteLength=12*len(vs),target=34962));raw+=struct.pack('<'+'f'*(3*len(vs)),*[x for r in vs for x in r])
        acc.append(dict(bufferView=len(v)-1,componentType=5126,count=len(vs),type='VEC3',min=[min(x) for x in zip(*vs)],max=[max(x) for x in zip(*vs)]))
        v.append(dict(buffer=0,byteOffset=len(raw),byteLength=2*len(fs),target=34963));raw=align(raw+struct.pack('<'+'H'*len(fs),*fs))
        acc.append(dict(bufferView=len(v)-1,componentType=5123,count=len(fs),type='SCALAR'))
        mesh.append(dict(name=p['id'],primitives=[dict(attributes={'POSITION':len(acc)-2},indices=len(acc)-1,material={'wood':0,'stone':1,'terrain_hypothesis':2}[p['material']])]))
        nodes.append(dict(mesh=len(mesh)-1,name=p['id']))
    mats=[dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=f,metallicFactor=0,roughnessFactor=.85),doubleSided=True) for n,f in [('wood',[.58,.32,.16,1]),('stone',[.43,.48,.46,1]),('terrain hypothesis',[.23,.51,.28,1])]]
    meta=dict(asset=dict(version='2.0',generator='R12 grid-constrained bridge study'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=mesh,materials=mats,buffers=[dict(byteLength=len(raw))],bufferViews=v,accessors=acc)
    j=align(json.dumps(meta,separators=(',',':')).encode(),b' ')
    return struct.pack('<4sII',b'glTF',2,28+len(j)+len(raw))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(raw),b'BIN\0')+raw
def draw_sections(out,document):
    colors=['#925630','#2f7e7a','#684ca6','#943f5b']
    for s0 in document['commonSections']:
        y=[p[3] for p in s0['ground']]; q=[p[0] for p in s0['ground']]
        data=[next(s for s in c['sections'] if s['id']==s0['id']) for c in document['candidates']]
        allY=y+[p[1] for r in data for p in r['surface']]
        f=lambda q:80+(q-min(s0['ground'])[0])*680/(max(s0['ground'])[0]-min(s0['ground'])[0])
        g=lambda y:284-(y-min(allY))*185/max(.001,max(allY)-min(allY))
        poly=lambda points,color:f'<polyline fill="none" stroke="{color}" stroke-width="3" points="'+ ' '.join(f'{f(x):.2f},{g(y):.2f}' for x,y in points)+'"/>'
        traces=[poly(zip(q,y),'#0c2630')]+[poly(a['surface'],clr) for a,clr in zip(data,colors) if a['surface']]
        legend=''.join(f'<text x="{70+i*188}" y="325" fill="{color}">{c["id"]} {("対象面なし" if r["worstStepM"] is None else str(round(r["worstStepM"]*1000,1))+" mm")}</text>' for i,(c,r,color) in enumerate(zip(document['candidates'],data,colors)))
        sz=s0['station'];desc=f'固定 DEM 1 m・共通測線 s={sz:.2f} m ｜黒: 現況地形；色: 案別の木面またはD仮造成'
        out.joinpath(s0['id']+'.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 844 360"><rect width="844" height="360" fill="#fbf7ec"/><g fill="#14272b" font-family="sans-serif"><text x="55" y="44" font-size="24">R12 {s0["id"]} 両岸共通全幅断面</text><text x="55" y="71">{desc}</text>{"".join(traces)}{legend}</g></svg>\n')
def draw_orth(out,c,d):
    styles={'wood':'#994823','stone':'#476873'}
    a=d['axis']['origin'];u=d['axis']['unit'];lv=d['axis']['lateral']
    def loc(v):
        x,y,z=v;xx=x-a[0];zz=z-a[1]
        return xx*u[0]+zz*u[1],xx*lv[0]+zz*lv[1],y
    for view,k in [('plan',1),('elevation',2)]:
        seg=[(p['material'],[loc(v) for v in p['vertices']]) for p in c['parts']]
        mx=[v[0] for _,vs in seg for v in vs];my=[v[k] for _,vs in seg for v in vs]
        X=lambda x:74+(x-min(mx))*680/max(.001,max(mx)-min(mx));Y=lambda y:246-(y-min(my))*160/max(.001,max(my)-min(my))
        target=lambda v:(X(v[0]),Y(v[k]))
        trace=[]
        for mat,ps in seg:
            if view=='plan':edges=(0,1,2,3,0)
            else:edges=(0,1,5,4,0,3,2,6,7,3)
            pts=' '.join(f'{target(ps[i])[0]:.2f},{target(ps[i])[1]:.2f}' for i in edges)
            trace.append(f'<polyline fill="none" stroke="{styles[mat]}" stroke-width="2" points="{pts}"/>')
        for sec in d['commonSections']:
            trace.append(f'<path stroke="#748785" stroke-dasharray="4 4" d="M{X(sec["station"]):.2f} 85 V255"/>')
        mxlo,mxhi,mylo,myhi=min(mx),max(mx),min(my),max(my)
        txt=f'橋軸 s {mxlo:.2f}〜{mxhi:.2f} m ｜{"横断 q" if k==1 else "標高 Y"} {mylo:.2f}〜{myhi:.2f} m'
        out.joinpath(c['id']+'-'+view+'.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 844 310"><rect width="844" height="310" fill="#fbf7ec"/><g fill="#14272b" font-family="sans-serif"><text x="55" y="42" font-size="24">{c["id"]} {view} ｜比較研究用</text>{"".join(trace)}<text x="65" y="280">{txt}　横と縦は別縮尺</text></g></svg>\n')
def table(path,cols,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(cols);w.writerows(rows)
def run(A):
    T=Terrain(A.dem)
    src=A.r11/'candidates.json'
    source=hashlib.sha256(src.read_bytes()).hexdigest()
    if source!=R11_HASH:raise ValueError('R11 geometry SHA mismatch')
    old=json.loads(src.read_text())
    if old['terrainSha256']!=PIN or old['originEN']!=list(ORIGIN) or old['axes']!='EYS':raise ValueError('coordinate identity mismatch')
    p=json.loads(A.parameters.read_text())
    D=build(T,[c for c in old['candidates'] if c['id'] in ('BR-A','BR-B','BR-C')],p,source)
    D['parameterSha256']=hashlib.sha256(A.parameters.read_bytes()).hexdigest()
    A.out.mkdir(parents=True,exist_ok=True)
    dump(D,A.out/'bridge.json')
    cols=list(D['candidates'][0]['metrics'])
    table(A.out/'comparison.csv',['id',*cols],([c['id'],*[c['metrics'][k] for k in cols]] for c in D['candidates']))
    table(A.out/'sections.csv',['model','id','station','q','eLocal','sLocal','groundY','surfaceY','surfaceMinusGround'],
      ([c['id'],s['id'],s['station'],q,e,z,y,dict(s['surface']).get(q),None if q not in dict(s['surface']) else dict(s['surface'])[q]-y]
       for c in D['candidates'] for s in s_own(c) for q,e,z,y in s['ground']))
    table(A.out/'seats.csv',['model','seat','parentWood','eEPSG','nEPSG','footprintM2','groundMinM','groundMaxM','penetrationM','intentionalEmbedM','interferenceM','directM2','postUpperM2','postLowerM2','proposedBedM2','structure'],
      ([c['id'],s['id'],s['bearable'],*s['centreEPSG6676'],s['footprintM2'],*s['groundBottomSignedRangeM'],s['maxUnintendedGroundPenetrationM'],s['maxPlannedEmbedmentM'],s['maxSeatOrPostInterferenceM'],s['directCrownContactM2'],s['postUpperContactM2'],s['postLowerContactM2'],s['hypotheticalPreparedSoilBedContactM2'],s['groundBearing']] for c in D['candidates'] for s in c['seats']))
    d=D['candidates'][-1]
    b=[(bk['id'],name,m,bk['gradePct'] if name=='combined_transition' else None,bk['runoffAlongPlane'] if name=='combined_transition' else 'UNKNOWN') for bk in d['banks'] for name,m in bk['options'].items()]
    b.extend((bed['id'],'seat_only',bed['earthworks'],None,'UNKNOWN') for bed in d['beds'])
    table(A.out/'earthworks.csv',['element','case','footprintM2','cutM3','fillM3','balanceM3','gradePct','surfaceRunoffDirection'],
          ([i,n,m['footprintM2'],m['cutM3'],m['fillM3'],m['balanceM3'],grade,drain] for i,n,m,grade,drain in b))
    draw_sections(A.out,D)
    for c in D['candidates']:
        (A.out/(c['id']+'.obj')).write_text(obj(c))
        (A.out/(c['id']+'.glb')).write_bytes(glb(c))
        draw_orth(A.out,c,D)
    surface=dict(id='BR-D-BANK-LAYER',parts=d['civilParts'])
    (A.out/'BR-D-BANK-LAYER.obj').write_text(obj(surface))
    (A.out/'BR-D-BANK-LAYER.glb').write_bytes(glb(surface))
    return D
def s_own(c):return c['sections']+c['nativeSections']
if __name__=='__main__':run(P.parse_args())

