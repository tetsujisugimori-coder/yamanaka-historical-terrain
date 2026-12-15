"""CPU orthographic illustration of actual fixed-R12 and new R14 geometry (not browser captures)."""
from pathlib import Path
from struct import unpack_from
import json,sys,numpy as np
from PIL import Image,ImageDraw
base=Path(sys.argv[1]); out=Path(sys.argv[2])
def tri(path):
 b=path.read_bytes();n=unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n])
 def data(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
  return np.frombuffer(b,dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],count=k*a['count'],offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k) / (255 if a['componentType']==5121 and a.get('normalized') else 1) if a['componentType']==5121 and a.get('normalized') else np.frombuffer(b,dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],count=k*a['count'],offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
 for node in j['nodes']:
  if 'mesh' not in node:continue
  for p in j['meshes'][node['mesh']]['primitives']:
   v=data(p['attributes']['POSITION']);idx=(data(p['indices']).ravel() if 'indices'in p else np.arange(len(v))).reshape(-1,3)
   c=(data(p['attributes']['COLOR_0'])[idx].mean(axis=1)[:,:3] if 'COLOR_0'in p['attributes'] else np.repeat([j['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]],len(idx),axis=0))
   yield node.get('name'),v[idx],c
def image(name, assets, center, shift, width, markers=None):
 canvas=Image.new('RGB',(1100,760),'#131e23'); draw=ImageDraw.Draw(canvas)
 u=np.array(shift,dtype=float);u/=np.linalg.norm(u)
 h=np.cross([0,1,0],u);h/=np.linalg.norm(h);up=np.cross(u,h)
 def pixels(p):return np.stack((550+p@h*1100/width,380-p@up*1100/width),axis=-1)
 xyz=np.concatenate([x for _,x,_ in assets]);col=np.concatenate([c for _,_,c in assets]); mat=xyz-center
 coords=pixels(mat);dep=mat.mean(axis=1)@u
 normals=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]);length=np.linalg.norm(normals,axis=1);shade=.70+.30*abs(normals@np.array([.23,.91,.34]))/np.maximum(length,1e-10)
 for i in np.argsort(dep):
  pts=coords[i]
  if pts[:,0].max()<0 or pts[:,0].min()>1100 or pts[:,1].max()<0 or pts[:,1].min()>760:continue
  color=tuple(np.clip((np.clip(col[i],0,1)**.82)*shade[i]*255,0,255).astype('uint8').tolist())
  draw.polygon([tuple(p) for p in pts], fill=color)
 for i,point in enumerate(markers or [],1):
  x,y=pixels(np.array(point)-center);draw.ellipse((x-11,y-11,x+11,y+11),fill='#ffc56e',outline='#20160e',width=2);draw.text((x-3,y-5),str(i),fill='#20160e')
 canvas.resize((880,608),Image.Resampling.LANCZOS).save(out/name,optimize=True)
assets=base/'previous/viewer/assets'
ls=json.loads((out/'landscape-register.json').read_text())['placements'];new=list(tri(out/'R15-landscape.glb'));old=list(tri(assets/'R12-landscape.glb'))
marks=[p['anchorsLocal'][len(p['anchorsLocal'])//2] for p in ls]
image('overview.png',[*tri(assets/'overview-R6-A.glb'),*old,*new],np.array([40,520,194]),[.23,1,.23],1230,marks)
for p,v in zip(ls,new):
 x,y,s=p['anchorsLocal'][len(p['anchorsLocal'])//2]
 image('site-'+p['id'].removeprefix('R15-C-').lower()+'.png',[*tri(assets/(p['view'][3:]+'-R6-A.glb')),*old,v],np.array([x,y,s]),[.45,.6,.7],26)
