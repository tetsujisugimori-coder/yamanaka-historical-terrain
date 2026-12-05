"""Post-reconnect reconstruction of adaptive STEP rigid-motion verifier."""
import argparse,itertools,sys,math,json,subprocess
from pathlib import Path
from functools import lru_cache
p=argparse.ArgumentParser();p.add_argument('castle',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
sys.path.insert(0,str(a.castle/'scripts/stage4b/wave7'))
from sweep import bounds,box_distance,read,moving,expected_area,face_area,distance,COMPARE_DOC,ROOT,PARTS,V,Z
sha='0779dbe3e3658d9c6899c43957f01ef4f8a538f8'
files=[COMPARE_DOC,ROOT/'assembly/stage4b-wave3/example.json',ROOT/'scripts/stage4b/wave7/sweep.py',*PARTS.values()]
for f in files:
    rel=str(f.relative_to(ROOT));blob=subprocess.check_output(['git','-C',str(ROOT),'show',sha+':'+rel]);assert f.read_bytes()==blob,rel
guard=.02
out={'provenance':'post-reconnect rerun; not initial evidence bytes','castle_head':sha,'castle_tree':'45d00cf2e1d1e4bc2455baa90b2775b672bd9092','fixed_files':len(files),'guard_mm':guard,'gates':{}}
for mode,doc,h in [('D4200',COMPARE_DOC,1800),('D2',ROOT/'assembly/stage4b-wave3/example.json',2000)]:
    S=read(doc);sides={k:moving(k) for k in S};P={'L':V(-h,200,0),'R':V(h,200,0)};R={}
    for k,s in S.items():
        b=bounds(s);m=sides[k]
        R[k]=max(math.hypot(x-P[m].x,y-200) for x,y in itertools.product((b[0],b[3]),(b[1],b[4]))) if m else 0
    @lru_cache(maxsize=3000)
    def posed(k,ang):
        s=S[k];m=sides[k]
        if ang and m:
            s=s.copy();s.rotate(P[m],Z,ang if m=='L' else -ang)
        return s,bounds(s)
    rows=[]
    for i,j in itertools.combinations(sorted(S),2):
        si,sj=sides[i],sides[j];target=expected_area(i,j,mode=='D4200')
        r={'pair':[i,j],'motion':[si,sj],'cells':0,'nodes':0,'cad_queries':0,'lower_bound_mm':None,'witness_mm':None,'positive_volume':[],'uncertified':[]};rows.append(r)
        if target is not None:
            assert si==sj
            exact,vol=distance(S[i],S[j]);actual=face_area(S[i],S[j])
            r['contact']={'target_mm2':target,'actual_mm2':actual,'dist_mm':exact,'intersection_mm3':vol}
            if abs(target-actual)>.01 or exact>.001 or vol>.001:r['uncertified'].append('designated contact')
            continue
        c=[(0.,0.,0.,0.)] if si==sj else [(0.,90. if 'L' in (si,sj) else 0.,0.,90. if 'R' in (si,sj) else 0.)]
        while c:
            l0,l1,r0,r1=c.pop();ls=(l0+l1)/2;rs=(r0+r1)/2;center={'L':ls,'R':rs,None:0};dx={'L':(l1-l0)/2,'R':(r1-r0)/2,None:0}
            pad=sum(R[k]*math.radians(dx[sides[k]]) for k in (i,j))+guard
            aa,ab=posed(i,center[si]);ba,bb=posed(j,center[sj]);lo=box_distance(ab,bb);r['nodes']+=1
            if lo<=pad:
                r['cad_queries']+=1;lo,vol=distance(aa,ba)
                if r['witness_mm'] is None or lo<r['witness_mm'][0]:r['witness_mm']=[lo,ls,rs]
                if vol>.001:r['positive_volume'].append([ls,rs,vol]);break
            if lo>pad:
                r['cells']+=1;v=lo-pad
                if r['lower_bound_mm'] is None or v<r['lower_bound_mm']:r['lower_bound_mm']=v
                continue
            if max(dx.values())<.025:
                r['uncertified'].append([l0,l1,r0,r1,lo])
                if len(r['uncertified'])>=8:break
                continue
            w={m:dx[m]*sum(R[k] for k in (i,j) if sides[k]==m) for m in 'LR'}
            if w['L']>=w['R']:c.extend([(l0,ls,r0,r1),(ls,l1,r0,r1)])
            else:c.extend([(l0,l1,r0,rs),(l0,l1,rs,r1)])
    fault=S['R-R01'].copy();fault.translate(V(-100,0,0));dd,vv=distance(S['L-R01'],fault);assert dd==0 and vv>.001
    bad=[r for r in rows if r['uncertified'] or r['positive_volume']]
    report={'members':len(S),'pairs':len(rows),'designated_contacts':sum('contact' in r for r in rows),'cells':sum(r['cells'] for r in rows),'cad_queries':sum(r['cad_queries'] for r in rows),'bad':bad,'worst_lower_bound_mm':min(r['lower_bound_mm'] for r in rows if r['lower_bound_mm'] is not None),'fault_intersection_mm3':vv,'status':'PASS' if not bad else 'UNCERTIFIED'}
    out['gates'][mode]={'rows':rows,'summary':report};print(mode,report,flush=True)
a.output.write_text(json.dumps(out,indent=2)+'\n')
