"""Build navigational present-day terrain excerpts, not archaeological polygons.
Usage: /usr/bin/python3 build-features-r6.py castle-dem-1m.tif out
"""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

import numpy as np
from osgeo import gdal

gdal.UseExceptions()
p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('output', type=Path)
args = p.parse_args()
out = args.output
out.mkdir(parents=True, exist_ok=True)
sha = lambda raw: hashlib.sha256(raw).hexdigest()
expected = '4da1dea8ef87e7bb0dbeb3a0edbf9959f2e93b5753343bb9224eee44bd10c850'
if sha(args.source.read_bytes()) != expected:
    raise ValueError('DEM hash mismatch')
dem = gdal.Open(str(args.source), gdal.GA_ReadOnly)
ORIGIN = (44862.121277226666, -93478.07235405142)
gt = dem.GetGeoTransform()
assert dem.GetSpatialRef().GetAuthorityCode(None) == '6676'
assert gt[1:3] == (1,0) and gt[4:] == (0,-1)
assert abs(gt[0] - ORIGIN[0] + 350) < 1e-7 and abs(gt[3] - ORIGIN[1] - 450) < 1e-7
z = dem.ReadAsArray()
assert z.dtype == np.float32

def height(e,n):
    x, y = e+349.5, 449.5-n
    ix, iy = math.floor(x), math.floor(y)
    tx, ty = x-ix, y-iy
    nw,ne,sw,se = map(float,z[iy:iy+2,ix:ix+2].flat)
    return nw*(1-tx-ty)+ne*tx+sw*ty if tx+ty<=1 else ne*(1-ty)+sw*(1-tx)+se*(tx+ty-1)

def xyz(e,n,hshift=0):
    return [e, round(height(e,n)+hshift,4), -n]

MUNICIPAL = 'https://www.city.mishima.shizuoka.jp/uploaded/attachment/1069.pdf'
SURVEY = 'https://www.city.mishima.shizuoka.jp/page/1301.html'
REPAIR = 'https://www.city.mishima.shizuoka.jp/page/2118.html'
OSM = 'https://www.openstreetmap.org/'
# Coordinates are hand-selected approximate navigation waypoints; not site stake-out.
# Related public map nodes are used only as a place-name cross check, not to define footprints.
specs = [
 ('honmaru','本丸',194,60,(145,10,252,103), ['4516883380'],
  '中心曲輪。北側の天守台・北堀と、西堀への架橋を別に観察。', '天守台・西堀・北堀。建物の位置・寸法、当時の地表を今回確定しない。'),
 ('ninomaru','二ノ丸（北条丸）',135,15,(84,-52,182,72), ['4511386512'],
  '本丸の西、元西櫓の東。公開見学図の二ノ丸と、市概説の北条丸に別個の曲輪IDを振らない。', '南虎口と段差、周辺の堀。二ノ丸橋と本丸西橋は別。'),
 ('kitanomaru','北ノ丸',198,128,(142,85,262,176), ['4524244192','4524244191'],
  '本丸から北方の尾根にある曲輪。現代の案内点・北堀の位置関係を観察。', '本丸北橋・北堀、北側の平場。上部建物は未制作。'),
 ('motonishi-yagura','元西櫓',72,-8,(36,-61,112,34), ['4511386513','4516215199'],
  '二ノ丸と西ノ丸の間。西櫓とは異なり、三島市の報告では礎石建物。', '溜池、元西櫓下の堀、二ノ丸橋。礎石・上部架構は現況DEMでは確認できない。'),
 ('sannomaru','三ノ丸周辺',176,-205,(103,-267,246,-114), ['4511386510','4511386511'],
  '三ノ丸堀の東、宗閑寺周辺の概略。現況には寺院・宅地・道路による改変がある。', '三ノ丸堀と東海道との位置関係。曲輪の正確な外縁は未確定。'),
 ('daizaki','岱崎出丸',49,-551,(-48,-632,183,-430), ['4507429761','4511334803','4507429755'],
  '南西側の出丸。一ノ堀と御馬場曲輪側の起伏を現況DEMで観察。', '一ノ堀・御馬場・すり鉢曲輪周辺の現況。尾根端に建物を新規配置していない。'),
]
extra = [
 ('nishinomaru','西ノ丸',27,-15,['4516215206']),
 ('nishi-yagura','西櫓周辺',-84,-38,['4515406610']),
 ('sannomaru-moat','三ノ丸堀',147,-200,['4511386510','4511386511']),
 ('old-tokaido','箱根旧街道付近',151,-302,['4507429760','4507429758']),
 ('honmaru-west-bridge','本丸西橋付近',180,36,[]),
 ('ninomaru-west-bridge','二ノ丸橋付近',90,-12,[]),
]
def asset(file,bounds,step):
    e0,n0,e1,n1 = bounds
    es = np.arange(e0,e1,step) + .5
    ns = np.arange(n1-1,n0-1,-step) + .5
    data = z[np.asarray(449.5-ns,dtype=int)[:,None],np.asarray(es+349.5,dtype=int)[None,:]]
    if not np.all(np.isfinite(data)) or np.min(data) < 1:
        raise ValueError('DEM has invalid height')
    E,N = np.meshgrid(es,ns)
    points = np.stack([E,data,-N],axis=-1).reshape(-1,3).astype('<f4')
    dr,dc = np.gradient(data,float(step))
    normals = np.stack([-dc, np.ones_like(data), -dr],axis=-1).reshape(-1,3)
    normals = (normals / np.linalg.norm(normals,axis=1)[:,None]).astype('<f4')
    slope = np.hypot(dr,dc)
    flat = np.clip(1-slope/.80,0,1)
    shade = .72 + np.clip((data-500)/100,0,1)*.26
    # Colour = display tint emphasizing slope, not a land-use or original material class.
    rgba = np.stack([(0.32-.07*flat)*shade,(.33+.12*flat)*shade,(.22+.02*flat)*shade,np.ones_like(shade)],axis=-1)
    col = np.rint(np.clip(rgba,0,1)*255).reshape(-1,4).astype('u1')
    idx = np.arange(len(points),dtype='uint32').reshape(data.shape)
    nw,ne,sw,se = idx[:-1,:-1],idx[:-1,1:],idx[1:,:-1],idx[1:,1:]
    tri = np.stack([nw,sw,ne,ne,sw,se],axis=-1).reshape(-1,3).astype('<u4')
    if len(tri) != 2*(data.shape[0]-1)*(data.shape[1]-1):
        raise AssertionError('invalid topology')
    v0,v1,v2 = points[tri[:,0]],points[tri[:,1]],points[tri[:,2]]
    assert np.all(np.cross(v1-v0,v2-v0)[:,1]==step**2)
    attributes = [points,normals,col,tri]
    raw = b''.join(a.tobytes() for a in attributes)
    assert len(raw)%4 == 0
    g = dict(asset={'version':'2.0','generator':'Yamanaka R6 immutable DEM excerpts'}, scene=0,scenes=[{'nodes':[0]}],
        nodes=[{'mesh':0,'name':file}],buffers=[{'byteLength':len(raw)}],
        meshes=[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'COLOR_0':2},'indices':3,'material':0,'mode':4}]}],
        materials=[{'name':'display tint, not historical land cover','pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'metallicFactor':0,'roughnessFactor':1}}],
        bufferViews=[dict(buffer=0,byteOffset=sum(x.nbytes for x in attributes[:i]),byteLength=a.nbytes,target=34962 if i<3 else 34963) for i,a in enumerate(attributes)],
        accessors=[dict(bufferView=0,componentType=5126,count=len(points),type='VEC3',min=points.min(0).tolist(),max=points.max(0).tolist()),
                   dict(bufferView=1,componentType=5126,count=len(normals),type='VEC3'),
                   dict(bufferView=2,componentType=5121,normalized=True,count=len(col),type='VEC4'),
                   dict(bufferView=3,componentType=5125,count=tri.size,type='SCALAR',min=[0],max=[len(points)-1])])
    j=json.dumps(g,separators=(',',':')).encode()
    j+=b' '*((-len(j))%4)
    glb=struct.pack('<4sII',b'glTF',2,len(j)+len(raw)+28)+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(raw),b'BIN\0')+raw
    if points[:,1].tobytes()!=data.astype('<f4').tobytes():
        raise AssertionError('changed source elevation')
    (out/file).write_bytes(glb)
    return {'file':file,'coverageLocalEN':[float(es[0]),float(ns[-1]),float(es[-1]),float(ns[0])],
      'requestedBoundsEN':list(bounds), 'viewportNotHistoricalBoundary':True,'nativeCentreStrideM':step,
      'vertices':len(points),'triangles':len(tri),'elevationM':[float(data.min()),float(data.max())],
      'reliefM':float(data.max()-data.min()), 'heightFullArrayByteEquality':True,'bytes':len(glb),'sha256':sha(glb)}

areas=[]
lookup={}
for id,name,e,n,bounds,nodes,role,attention in specs:
    anchor=xyz(e,n)
    file=id+'-R6-A.glb'
    stats=asset(file,bounds,1)
    d=1.30 if id in ('daizaki','sannomaru') else 1
    camera=[[round(e+46*d,2),round(anchor[1]+65*d,2),round(-n+64*d,2)],anchor]
    le=e+min(12,bounds[2]-e-3); ln=n-min(18,n-bounds[1]-3)
    low=[xyz(le,ln,5),xyz(e,n,1)]
    area=dict(id=id,name=name,anchor=anchor,camera=camera,low=low,file=file,coverageLocalEN=stats['coverageLocalEN'],
       stats=stats,role=role,attention=attention,status='current terrain only / approximate observation anchor',
       mapRefs=[MUNICIPAL+'#page=5',SURVEY,*[OSM+'node/'+i for i in nodes]])
    areas.append(area); lookup[id]=(name,e,n)
for id,name,e,n,_ in extra: lookup[id]=(name,e,n)
overview=asset('overview-R6-A.glb',(-300,-640,345,245),4)
overview.update(camera=[[-420,1170,650],[40,533,202]], status='current 4 m crop; no archaeological extent implied')

relations=[
 ('R6-R01','honmaru','ninomaru','bridge-location', '本丸西堀の現代整備橋と土橋の位置関係。歴史位置・桁の特定は別審査。',None),
 ('R6-R02','honmaru','kitanomaru','archaeology-relation', '発掘では本丸北堀の木製架橋の痕跡。線は現測経路ではない。',None),
 ('R6-R03','ninomaru','motonishi-yagura','archaeology-relation','北条丸西堀の発掘橋脚台、現代の二ノ丸橋。本丸西橋と別物。',None),
 ('R6-R04','motonishi-yagura','nishinomaru','schematic-relation','尾根上の並びを図示。溜池・斜面の付近に現在の見学路があるが、その線形は転用しない。',None),
 ('R6-R05','nishinomaru','nishi-yagura','archaeology-relation','市概説の土橋を参照する関係。現在の橋・中心線・改修時期は未照合。',None),
 ('R6-R06','ninomaru','sannomaru','schematic-relation','両曲輪と水の手の方向関係。虎口・池の迂回・造成は未設計。',[(152,-64)]),
 ('R6-R07','sannomaru','old-tokaido','modern-reference','三ノ丸・三ノ丸堀と箱根旧街道の方向関係。現在の公園案内を参照し、1590年の線形にしない。',[(151,-244)]),
 ('R6-R08','old-tokaido','daizaki','schematic-relation','旧街道側から出丸への方向関係。南櫓の所在地・通行・線形を確定しない。',[(142,-403),(107,-484)]),
]
routes=[]
for id,src,dst,status,interpretation,way in relations:
    _,se,sn=lookup[src]
    _,te,tn=lookup[dst]
    en=[(se,sn),*(way or []),(te,tn)]
    profile=[]
    total=0
    peak=0
    for (e1,n1),(e2,n2) in zip(en,en[1:]):
        D=math.hypot(e2-e1,n2-n1)
        k=math.ceil(D/1.0)
        new=[(total+D*i/k,height(e1+(e2-e1)*i/k,n1+(n2-n1)*i/k)) for i in range(k+1)]
        peak=max(peak,*[abs((hb-ha)/(db-da)) for (da,ha),(db,hb) in zip(new,new[1:])])
        profile.extend(new if not profile else new[1:]); total+=D
    # Draw sparse elevated terrain traces for relation diagram, never align as geometric walking paths.
    overlay=[]
    for (e1,n1),(e2,n2) in zip(en,en[1:]):
        k=math.ceil(math.hypot(e2-e1,n2-n1)/4)
        new=[xyz(e1+(e2-e1)*i/k,n1+(n2-n1)*i/k,5) for i in range(k+1)]
        overlay.extend(new if not overlay else new[1:])
    routes.append(dict(id=id,fromId=src,toId=dst,status=status,label=lookup[src][0]+' → '+lookup[dst][0],
        interpretation=interpretation,points=overlay,proxy=True,demPlanLengthM=round(total,2),
        demEndpointDeltaM=round(profile[-1][1]-profile[0][1],2),
        demMaxAbsGradePct=round(100*peak,1),profile=[[round(d,3),round(h,3)] for d,h in profile],
        constructionVolume=None,volumeReason='通路の幅・施工面・歴史線形を固定していないため算出しない。',
        warning='案内点結びの現況DEM断面。橋面・段・実測経路の長さや勾配ではなく歩行案内に使用不可。'))
refs={'municipalMap':MUNICIPAL,'municipalMapSHA256':'ddee49d3fd578f5fc525d0e4dd67173060dee0d55e3b0ece91915cc5e546396a',
      'cityExcavation':SURVEY,'modernRestoration':REPAIR,'osmAttribution':'© OpenStreetMap contributors',
      'osmCopyright':'https://www.openstreetmap.org/copyright',
      'anchorUncertainty':'三島市案内図には数値基準点がないため幾何変換せず。公開地図の現地案内点と尾根・堀の形で位置を照合し、目安として丸めた。位置精度は未測定。R5の旧視点は旧検証位置であり、新しく同地の位置を裏付けない。'}
book=dict(version=1,crs='EPSG:6676', localOriginEN=ORIGIN, displayAxis='[E-originE,height,-(N-originN)]',
          sourceDemSha256=expected, attribution='国土地理院「地理院タイル・標高タイル」を加工',
          areas=areas, overview=overview, routes=routes, sources=refs,
          labels=[dict(id=i,name=j,anchor=xyz(e,n),nodes=k) for i,j,e,n,k in extra],
          unplaced=[
           {'id':'minami-yagura','name':'南櫓','status':'PLACE_UNCONFIRMED','reason':'三島市の南西尾根の配列に記述あり。正本図・公開基準点と未照合。'},
           {'id':'raoshiba','name':'ラオシバ','status':'PLACE_UNCONFIRMED','reason':'三島市の北方尾根の配列に記述あり。外郭の正確な範囲・位置は未照合。'},
           {'id':'nishikido','name':'西木戸','status':'LEGACY_REFERENCE_ONLY','reason':'R5西側の参考配置は対照として維持。現況Aとの個別施設位置の照合は別。'},
          ])
(out/'features-r6.json').write_text(json.dumps(book,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print([(a['id'],a['stats']['vertices'],a['stats']['reliefM'],a['anchor']) for a in areas])
print('overview',overview)
