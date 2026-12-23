"""Check output against the fixed DEM with independently parsed glTF views.
Usage: /usr/bin/python3 verify-features-r6.py castle-dem-1m.tif output
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
from osgeo import gdal

cli=argparse.ArgumentParser()
cli.add_argument('dem',type=Path)
cli.add_argument('out',type=Path)
opts=cli.parse_args()
gdal.UseExceptions()
A=gdal.Open(str(opts.dem),gdal.GA_ReadOnly)
dem=A.ReadAsArray()
doc=json.loads((opts.out/'features-r6.json').read_text(encoding='utf-8'))
h=hashlib.sha256
assert h(opts.dem.read_bytes()).hexdigest()==doc['sourceDemSha256']
assert doc['crs']=='EPSG:6676'
assert doc['displayAxis']=='[E-originE,height,-(N-originN)]'

def decode(raw):
    magic,vers,alllen,jlen,jtyp=struct.unpack_from('<4sIII4s',raw)
    assert (magic,vers,alllen,jtyp)==(b'glTF',2,len(raw),b'JSON')
    j=json.loads(raw[20:20+jlen])
    blen,btyp=struct.unpack_from('<I4s',raw,20+jlen)
    assert blen==len(raw)-28-jlen and btyp==b'BIN\x00'
    assert j['buffers'][0]['byteLength']==blen
    def arr(ix,shape):
        a=j['accessors'][ix]
        v=j['bufferViews'][a['bufferView']]
        dt={5126:'<f4',5121:'u1',5125:'<u4'}[a['componentType']]
        q=np.frombuffer(raw,dtype=dt,count=a['count']*shape,offset=28+jlen+v['byteOffset']+a.get('byteOffset',0))
        return q.reshape(-1,shape)
    prim=j['meshes'][0]['primitives'][0]
    return arr(prim['attributes']['POSITION'],3),arr(prim['indices'],1).reshape(-1,3)

def validate(raw,f):
    assert h(raw).hexdigest()==f['sha256']
    pts,tri=decode(raw)
    assert len(pts)==f['vertices'] and len(tri)==f['triangles'] and tri.max()<len(pts)
    x=pts[:,0]+349.5
    y=pts[:,2]+449.5
    assert (x==x.astype(int)).all() and (y==y.astype(int)).all()
    assert (x.min()>=0 and x.max()<dem.shape[1] and y.min()>=0 and y.max()<dem.shape[0])
    np.testing.assert_array_equal(pts[:,1],dem[y.astype(int),x.astype(int)])
    assert pts[:,1].tobytes()==dem[y.astype(int),x.astype(int)].astype('<f4').tobytes()
    np.testing.assert_equal([pts[:,0].min(),-pts[:,2].max(),pts[:,0].max(),-pts[:,2].min()], f['coverageLocalEN'])
    e=np.vstack([tri[:,0:2],tri[:,1:3],tri[:,[0,2]]]); e.sort(axis=1)
    edges,count=np.unique(e,axis=0,return_counts=True)
    assert set(count)=={1,2}
    border=edges[count==1]
    X,Y=pts[border,0],pts[border,2]
    assert np.all(((X[:,0]==X[:,1]) & np.isin(X[:,0],[x.min()-349.5,x.max()-349.5])) |
                   ((Y[:,0]==Y[:,1]) & np.isin(Y[:,0],[y.min()-449.5,y.max()-449.5])))
    return len(pts),len(tri),len(border)

npts=ntri=0
results=[]
base=lambda a:a['stats']
outputs=[doc['overview']]+list(map(base,doc['areas']))
for f in outputs:
    raw=(opts.out/f['file']).read_bytes()
    v,t,b=validate(raw,f)
    npts+=v;ntri+=t
    results.append(dict(file=f['file'],vertices=v,triangles=t,boundaryEdges=b,status='PASS'))
labels={q['id']:q for q in [*doc['labels'],*doc['areas']]}
assert len(labels)==len(doc['labels'])+len(doc['areas'])
for q in doc['areas']:
    e,hgt,s=q['anchor']
    a,b,c,d=q['coverageLocalEN']
    assert a<e<c and b<-s<d and q['camera'][1]==q['anchor']
assert len({r['id'] for r in doc['routes']})==len(doc['routes'])
for r in doc['routes']:
    assert r['fromId'] in labels and r['toId'] in labels and r['proxy'] and r['constructionVolume'] is None
    assert all(a[0]<b[0] for a,b in zip(r['profile'],r['profile'][1:]))
    for pts,id in [(r['points'][0],r['fromId']),(r['points'][-1],r['toId'])]:
        pos=labels[id]['anchor']
        np.testing.assert_allclose([pts[0],pts[1]-5,pts[2]],pos,atol=0.00011,rtol=0)
# Negative controls: internally plausible changed height and a changed index cannot be approved by updating only the asset digest.
f=outputs[0]; raw=(opts.out/f['file']).read_bytes()
jl=struct.unpack_from('<I',raw,12)[0]; k=28+jl
bad=bytearray(raw); struct.pack_into('<f',bad,k+4,struct.unpack_from('<f',raw,k+4)[0]+0.5)
try:
    validate(bad,{**f,'sha256':h(bad).hexdigest()})
except AssertionError: pass
else: raise AssertionError('failed to reject altered DEM elevation')
bad=bytearray(raw);struct.pack_into('<I',bad,len(raw)-4,f['vertices']+2)
try:
    validate(bad,{**f,'sha256':h(bad).hexdigest()})
except AssertionError: pass
else: raise AssertionError('failed to reject out-of-range vertex')
print(json.dumps({'assets':results,'vertexChecks':npts,'triangles':ntri,'routesChecked':len(doc['routes']),
    'negativesRejected':['wrong_height_with_correct_new_hash','bad_index_with_correct_new_hash']},indent=2))
