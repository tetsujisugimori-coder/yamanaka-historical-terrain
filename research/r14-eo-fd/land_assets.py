from pathlib import Path
import struct,json,hashlib,csv,math
d=Path('../land/out')
g=(d/'R14-landscape.glb').read_bytes()
magic,version,size=struct.unpack('<4sII',g[:12])
assert magic==b'glTF' and version==2 and size==len(g)
n,kind=struct.unpack('<I4s',g[12:20]); assert kind==b'JSON'
gl=json.loads(g[20:20+n])
r=json.loads((d/'landscape-register.json').read_text())
p=r['placements']; ids={x['id'] for x in p}; assert len(ids)==len(p)
print('GLB:',[n.get('name') for n in gl.get('nodes',[])])
print('registry:',sorted(ids))
cs=list(csv.DictReader((d/'landscape-civil.csv').open()))
for x in p:
 if 'polylineEN' not in x:continue
 rows=[y for y in cs if y['id']==x['id']]
 assert len(rows)==len(x['anchorsLocal'])==len(x['polylineEN'])
 worst=max(max(math.dist((float(y['easting_m']),float(y['northing_m'])),en),abs(float(y['ground_m'])-anchor[1])) for y,en,anchor in zip(rows,x['polylineEN'],x['anchorsLocal']))
 print(x['id'],len(rows),'max EN/Z difference',worst)
 assert worst<2e-6,(x['id'],worst)
