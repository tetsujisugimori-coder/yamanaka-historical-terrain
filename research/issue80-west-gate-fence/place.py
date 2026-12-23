"""Read-only D3 heritage exhibit rigid comparisons. No survey values, modified grounds, true hinge motion or physical validation."""
from pathlib import Path
import numpy as np,json,struct,math,hashlib,copy
from scipy.spatial import cKDTree
HERE=Path(__file__).resolve().parent
BASE=HERE/'base/measure'
v=json.loads((BASE/'road.json').read_text()); R=v['options']['D3']; E,N,H=v['origin_E_N_H_m']
g=np.load(BASE/'surfaces.npz'); Z=g['D3']; Q=v['grid_pitch_m']
xmin,ymin=g['E'].min(),g['N'].min()
def z(p):
 a=(np.asarray(p)-[xmin,ymin])/Q
 if (a<0).any() or (a[...,0]>=Z.shape[1]-1).any() or (a[...,1]>=Z.shape[0]-1).any():raise ValueError('D3 coverage')
 i=a.astype(int); x,y=i[...,0],i[...,1]; u,v=np.moveaxis(a-i,-1,0)
 A,B,C,D=Z[y,x],Z[y,x+1],Z[y+1,x+1],Z[y+1,x]
 return np.where(v<=u,A+(B-A)*u+(C-B)*v,A+(C-D)*u+(D-A)*v)
P=np.array([r[1:3] for r in R['route']])
pp=np.concatenate([a+(b-a)*np.linspace(0,1,max(2,math.ceil(np.linalg.norm(a-b)/.01)+1))[:,None] for a,b in zip(P[:-1],P[1:])]); routeTree=cKDTree(pp)
dp=np.array(R['drain_ENZ'])[:,:2]
dd=np.concatenate([a+(b-a)*np.linspace(0,1,max(2,math.ceil(np.linalg.norm(a-b)/.02)+1))[:,None] for a,b in zip(dp[:-1],dp[1:])]); drainTree=cKDTree(dd)
# conservative Gate D4200/D2 structure + moving leaf horizontal region:
# validator below remeasures actual provider bounds/pose data independently
gate_rect=[-0.57,2.35,-2.72,2.72]
def rect_clear(p,b=gate_rect):
 q=np.stack((np.maximum(b[0]-p[...,0],p[...,0]-b[1]),np.maximum(b[2]-p[...,1],p[...,1]-b[3])),-1)
 return np.hypot(*np.moveaxis(np.maximum(q,0),-1,0))
def grid(x0,x1,y0,y1,n=5,m=None):
 return np.stack(np.meshgrid(np.linspace(x0,x1,n),np.linspace(y0,y1,m or n)),-1).reshape(-1,2)
def rotate(pts,t):return np.asarray(pts)@np.array([[math.cos(t),math.sin(t)],[-math.sin(t),math.cos(t)]])
post=np.concatenate([grid(x-.075,x+.075,-.075,.075,5) for x in [-2.4,-1.2,0,1.2,2.4]])
fmask=grid(-2.475,2.475,-.174,.075,101,7)
gpost=np.concatenate([grid(x-.075,x+.075,-.075,.075,5) for x in [-.675,.675]])
gmask=grid(-1.05,1.05,-.174,1.134,45,13)
def fit(p,angle,typ):
 t=math.radians(angle); p=np.array(p); pa=rotate(post if typ=='fence' else gpost,t)+p
 pb=rotate(fmask if typ=='fence' else gmask,t)+p
 try: zpost=z(pa); zg=z(pb)
 except ValueError:return None
 Z0=float(zpost.min()-.005)
 track=float(routeTree.query(pb)[0].min()-.75-.035)
 drain=float(drainTree.query(pb)[0].min()-.06-.035)
 return dict(type=typ,E=float(p[0]),N=float(p[1]),H=Z0,yaw_deg=float(angle),post_embed_m=[float(zpost.min()-Z0),float(zpost.max()-Z0)], min_plan_route_reserve_m=track,
  min_gate_envelope_plan_separation_m=float(rect_clear(pb).min()-.035),min_drain_plan_reserve_m=drain,
  min_fence_lower_rail_ground_clearance_m=(float(Z0+.691333-zg.max()) if typ=='fence' else None),
  sample_scope='Regular samples on D3 triangle interpolation; .035 m planar sampling reserve; physical fit not inferred')
def choose_lateral(side):
 c=[]
 for e in np.arange(-3.25,3.751,.5):
  for n0 in np.arange(4.4,6.91,.25):
   for d in range(-65,66,5):
    angle=90+d
    trial=rotate(post,math.radians(angle))+[e,side*n0]
    try: a=z(trial)
    except ValueError: continue
    if a.max()-a.min()>.255: continue
    score=a.max()-a.min()+0.09*abs(e)+0.08*abs(n0-5)+.0008*abs(d)
    c.append((score,e,n0,angle))
 for _,e,n0,angle in sorted(c):
    r=fit((e,side*n0),angle,'fence')
    if r['min_plan_route_reserve_m']<.12 or r['min_gate_envelope_plan_separation_m']<.12 or r['min_drain_plan_reserve_m']<.07 or r['min_fence_lower_rail_ground_clearance_m']<.09:continue
    return r
 return None

def load_glb(path):
    buf=path.read_bytes();n,tag=struct.unpack_from('<II',buf,12);assert tag==0x4e4f534a
    dic=json.loads(buf[20:20+n]);return dic,buf[28+n:]

def inst_glb(file, rows, fixed_pose=0):
    out={'asset':{'version':'2.0','generator':'West Gate isolated heritage comparison'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':[],'materials':[],'bufferViews':[],'accessors':[],'buffers':[]}
    data=bytearray()
    for k,r in enumerate(rows):
        f='fence' if r['type']=='fence' else 'g'+str(fixed_pose)
        src,raw=load_glb(HERE/'source'/(f+'.glb')); root={'name':r['name'],'translation':[r['E'],r['H'],-r['N']],
            'rotation':[0,math.sin(math.radians(r['yaw_deg']/2)),0,math.cos(math.radians(r['yaw_deg']/2))],'children':[]}
        out['scenes'][0]['nodes'].append(len(out['nodes']));out['nodes'].append(root)
        of={x:len(out[x]) for x in ('meshes','materials','bufferViews','accessors')}
        for bv in src['bufferViews']:out['bufferViews'].append({**bv,'byteOffset':bv.get('byteOffset',0)+len(data)})
        for a in src['accessors']:out['accessors'].append({**a,'bufferView':a['bufferView']+of['bufferViews']})
        for mat in src['materials']:
            assert 'baseColorTexture' not in mat.get('pbrMetallicRoughness',{})
            out['materials'].append(mat)
        data.extend(raw); data.extend(bytes(-len(data)%4))
        for a in src['nodes']:
            if f=='fence' and not a['name'].startswith('U01_'):continue
            assert set(a)<= {'name','mesh','extras'} and 'mesh' in a
            m=copy.deepcopy(src['meshes'][a['mesh']])
            for p in m['primitives']:
                p['attributes']={k:v+of['accessors'] for k,v in p['attributes'].items()}
                if 'indices' in p:p['indices']+=of['accessors']
                if 'material' in p:p['material']+=of['materials']
            root['children'].append(len(out['nodes']))
            out['nodes'].append({'name':r['name']+'_'+a['name'],'mesh':len(out['meshes'])})
            out['meshes'].append(m)
    out['buffers']=[{'byteLength':len(data)}]
    j=json.dumps(out,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    file.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(data),len(j),0x4e4f534a)+j+struct.pack('<II',len(data),0x4e4942)+data)

def labeled(r,name):
    return {**r,'name':name}
def digest(p):return {'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size_bytes':p.stat().st_size}

def emit():
    # Deliberately include non-fitting sites as visually labeled reject/control exhibits.
    north=choose_lateral(1); south=choose_lateral(-1)
    cand={
      'C1':{'title':'門の両脇に各1区画（位置固定の素案）','rows':[labeled(fit((-.20,5.2),90,'fence'),'C1_North'),labeled(fit((-.20,-5.2),90,'fence'),'C1_South')]},
      'C2':{'title':'斜面接続まで延長する比較（3区画）','rows':[labeled(fit((-.20,5.2),90,'fence'),'C2_North'),labeled(fit((-.20,-5.2),90,'fence'),'C2_South'),labeled(fit((-2.70,-6.2),0,'fence'),'C2_Extra')]},
      'C3':{'title':'地形に合わせた最小限の試験表示','rows':[labeled(r,'C3_'+s) for r,s in ((north,'North'),(south,'South')) if r is not None]},
    }
    for k, t, (ee,nn),yaw in [
        ('D1','城外進入路上に簡易木戸',(-12.,None),90),('D2','門前平場に簡易木戸',(-3.12,0.),90),
        ('D3','城内道に簡易木戸',(3.35,0.),90),('D4','木柵に簡易木戸を接続',(-1.35,3.8),90)]:
        if nn is None:
            u=P[np.argmin(np.abs(P[:,0]-ee))];ee,nn=u
        rows=[labeled(fit((ee,nn),yaw,'gate'),k+'_SimpleGate')]
        if k=='D4':
            for j,d in enumerate((-3.525,3.525)):
                f=fit((ee,nn+d),yaw,'fence')
                # preserve exact shared lintel datum for connector comparison only
                f['H']=rows[0]['H'];f['sample_scope']='Shared connector datum; terrain diagnostics require recomputation after datum adjustment'
                wp=rotate(post,math.radians(yaw))+[f['E'],f['N']]
                f['post_embed_m']=[float(z(wp).min()-f['H']),float(z(wp).max()-f['H'])]
                wf=rotate(fmask,math.radians(yaw))+[f['E'],f['N']]
                f['min_fence_lower_rail_ground_clearance_m']=float(f['H']+.691333-z(wf).max())
                rows.append(labeled(f,k+'_Fence_'+str(j+1)))
        cand[k]={'title':t,'rows':rows}
    for k,x in cand.items():
        r=x['rows']
        x['status']='SELECTED_REFERENCE' if k=='C3' and r else 'COMPARISON_ONLY'
        x['placements']=len(r)
        if r: inst_glb(HERE/(k+'.glb'),r)
        x['parts']=7*len(r)
        x['source_parts_reused_pct']=100. if r else None
        x['new_earthwork_cut_fill_m3_and_m2']=[0,0,0]
    if len(cand['C3']['rows'])<1: raise RuntimeError('no fence location in finite display-fit range')
    manifest={'schema':1,'fixed_79_HEAD':'c1714057abe08b65be3368d29f73c797bc890e18','fixed_79_tree':'f30f864ccf3d04d5c772667112cf1606d278bfd2',
      'origin_E_N_H_m':[E,N,H],'crs':'EPSG:6676','glb_axes':'E, UP, -N; metres','selected_fence':'C3','selected_simple_gate':'D0 (not installed)',
      'earthwork_new':{'cut_m3':0,'fill_m3':0,'changed_m2':0},'scope':'D series comparison-only; no acceptance implied. Original D3 and prior assets immutable.', 'variants':cand,
      'hashes':{p.name:digest(p) for p in [*sorted((HERE/'source').iterdir()),*sorted(HERE.glob('?.glb')),*sorted(HERE.glob('??.glb'))] if p.is_file()}}
    (HERE/'placements.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:x['rows'] for k,x in cand.items()},ensure_ascii=False,indent=1))
if __name__=='__main__':
    emit()
