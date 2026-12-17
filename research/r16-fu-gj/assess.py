from pathlib import Path
import json,struct,numpy as np
p=Path(__file__).parent
e=p/'exact'; old=e/'Landscape-R15/R15-landscape.glb'
exec((e/'Landscape-R15/render-r15.py').read_text().split("assets=base/")[0].replace("base=Path(sys.argv[1]); out=Path(sys.argv[2])","out=p"))
terrain=list(tri(e/'R12/previous/viewer/assets/ninomaru-R6-A.glb'))
T=np.concatenate([x for _,x,_ in terrain])
print([(n,len(t)) for n,t,_ in terrain])
def clearance(points,T):
 u=T[:,1]-T[:,0];v=T[:,2]-T[:,0];d=u[:,0]*v[:,2]-u[:,2]*v[:,0];keep=np.abs(d)>1e-9
 out=[]
 for x,y,z in points:
  a,b=x-T[:,0,0],z-T[:,0,2];f=np.divide(a*v[:,2]-b*v[:,0],d,where=keep,out=np.full(len(d),np.nan));g=np.divide(u[:,0]*b-u[:,2]*a,d,where=keep,out=np.full(len(d),np.nan))
  m=(f>=-1e-7)&(g>=-1e-7)&(f+g<=1+1e-7)
  out.append(y-max((T[:,0,1]+f*u[:,1]+g*v[:,1])[m],default=np.nan))
 return np.array(out)
raw=old.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);b=bytearray(raw[28+n:]);node=next(q for q in g['nodes'] if 'NINO' in q['name']); pr=g['meshes'][node['mesh']]['primitives'][0]
def arr(id):
 a=g['accessors'][id];v=g['bufferViews'][a['bufferView']];k=3 if a['type']=='VEC3' else 1
 return np.frombuffer(b,dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
v=arr(pr['attributes']['POSITION']);inds=(arr(pr['indices']) if 'indices' in pr else np.arange(len(v))).reshape(-1,3)
def sample():
 t=v[inds]; w=np.array([(i/6,j/6,1-(i+j)/6) for i in range(7) for j in range(7-i)])
 groups={'vertices':np.unique(v,axis=0),'edge_midpoints':((t+np.roll(t,-1,axis=1))/2).reshape(-1,3),'centroids':t.mean(axis=1),'dense_barycentric':np.einsum('wk,tkd->twd',w,t).reshape(-1,3)}
 result={}
 for label,pp in groups.items():
  c=clearance(pp,T); m=np.nanargmin(c);result[label]={'n':len(c),'no_match':int(np.isnan(c).sum()),'negative':int((c<0).sum()),'min_mm':c[m]*1000,'index':int(m),'xyz':pp[m].tolist()}
 return result
before=sample(); print(before)
bad=np.all(v==np.array(before['vertices']['xyz']),axis=1);assert before['vertices']['negative']==1 and abs(before['vertices']['min_mm']+4.21)<.3
v[bad,1]+=.010
after=sample(); print(after)
a=g['accessors'][pr['attributes']['POSITION']];a['min']=v.min(axis=0).tolist();a['max']=v.max(axis=0).tolist()
s=json.dumps(g,separators=(',',':')).encode();s+=b' '*((-len(s))%4)
out=p/'R16-Ninonomaru-local-candidate.glb';out.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(s)+len(b))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(b),b'BIN\0')+b)
(p/'Ninonomaru-geometry.json').write_text(json.dumps({'before':before,'after':after,'change':'1 local candidate vertex y+0.010m. No site claims.'},indent=2))
pairs=[(old,'R15'),(out,'R16')];out=p
for f,label in pairs:
 nn=[(nm,t,c) for nm,t,c in tri(f) if 'NINO' in nm]
 image(label+'-Ninonomaru.png',terrain+nn,np.array(before['vertices']['xyz']),[.45,.6,.7],12)
