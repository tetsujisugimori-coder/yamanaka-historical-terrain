"""CAD transfer: EYS metre geometry rotates to right-handed East/North/Up in mm."""
import argparse, json, os, math, hashlib, re
from pathlib import Path
import cadquery as cq
def solid(p, origin):
 def vec(v): return cq.Vector((v[0]-origin[0])*1000, -(v[2]-origin[2])*1000,(v[1]-origin[1])*1000)
 v=[vec(x) for x in p['vertices']]
 faces=[cq.Face.makeFromWires(cq.Wire.makePolygon([v[i] for i in a]+[v[a[0]]])) for a in p['faces']]
 s=cq.Solid.makeSolid(cq.Shell.makeShell(faces))
 if not s.isValid(): raise ValueError('invalid shell '+p['id'])
 z=abs(s.Volume())/1e9
 if not math.isclose(z,p['volumeM3'],rel_tol=2e-10,abs_tol=2e-10):raise ValueError('solid volume mismatch '+p['id'])
 return s
def generate(path,out):
 c=json.loads(path.read_text()); rows=[]
 for m in c['candidates']:
  assembly=cq.Assembly(name=m['id'])
  origin=[c['axis']['origin'][0],580,c['axis']['origin'][1]]
  for p in m['parts']:
   s=solid(p,origin);col=cq.Color(.62,.40,.22) if p['material']=='wood' else cq.Color(.46,.51,.54)
   assembly.add(s,name=p['id'],color=col)
  fn=out/'models'/m['id']/(m['id']+'.step'); assembly.export(str(fn))
  # Source construction has no clock dependency; only STEP header timestamp varies.
  data=fn.read_text(); data=re.sub(r"(?m)^FILE_NAME\(.*?;", lambda q:re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}","2026-12-13T11:34:00",q.group()),data,flags=re.S)
  fn.write_text(data)
  got=cq.importers.importStep(str(fn)).solids().vals()
  predicted=sum(p['volumeM3'] for p in m['parts']); calc=sum(abs(x.Volume()) for x in got)/1e9
  if len(got)!=len(m['parts']) or not all(s.isValid() for s in got) or not math.isclose(calc,predicted,rel_tol=2e-9): raise ValueError('CAD round-trip '+m['id'])
  rows.append({'id':m['id'],'count':len(got),'cadVolumeM3':calc,'quantityVolumeM3':predicted,'originEYS':origin,'units':'mm','sha256':hashlib.sha256(fn.read_bytes()).hexdigest()})
 (out/'STEP-READBACK.json').write_text(json.dumps({'cadquery':cq.__version__,'result':rows},indent=2)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('candidates',type=Path);a.add_argument('out',type=Path);args=a.parse_args()
 generate(args.candidates,args.out)
