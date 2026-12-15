from pathlib import Path
import base64, copy, hashlib, html, io, json, math, re, struct, sys, zipfile
import numpy as np
src=Path(sys.argv[1])
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
land=out/'Landscape-R15'; land.mkdir(exist_ok=True)
with zipfile.ZipFile(src) as z:
 if z.testzip(): raise ValueError('CRC')
 if any(Path(x).is_absolute() or '..' in Path(x).parts for x in z.namelist()): raise ValueError('unsafe names')
 z.extractall(out)
base=out/'Landscape'
read=lambda p: p.read_text(encoding='utf-8')
write=lambda p,s: p.write_text(s,encoding='utf-8')
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=base/'R14-landscape.glb'; raw=old.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]
g=json.loads(raw[20:20+n]); buf=bytearray(raw[28+n:])
data=json.loads(read(base/'landscape-register.json'))
source=copy.deepcopy(data)
revisions=[
 ('本丸｜主動線の幅比較',.84,1.0,'幅のみ変更。建物等との離隔は未確定。'),
 ('二ノ丸｜中央を強調する土面断片',.89,.78,'両端を中央へ寄せる。曲輪間はつながない。'),
 ('元西櫓｜補助動線の短縮比較',.86,.74,'立ち寄る範囲の比較。施設の入口確定ではない。'),
 ('三ノ丸｜高さを抑えた縁の柵',None,.82,'地表より上の高さのみ調整。埋込み部分は維持。'),
 ('岱崎出丸｜見通しを比較する低い柵',None,.66,'地表より上の高さのみ調整。史料による高さ確定ではない。')]
for node,p,(name,wide,factor,note) in zip(g['nodes'],data['placements'],revisions,strict=True):
 prim=g['meshes'][node['mesh']]['primitives'][0]
 a=g['accessors'][prim['attributes']['POSITION']]; bv=g['bufferViews'][a['bufferView']]
 off=bv.get('byteOffset',0)+a.get('byteOffset',0)
 v=np.frombuffer(buf,dtype='<f4',count=a['count']*3,offset=off).reshape(-1,3)
 oldv=v.copy(); anchors=np.array(p['anchorsLocal'],float)
 direction=(anchors[-1]-anchors[0])[[0,2]]; length=np.linalg.norm(direction); direction/=length
 origin=anchors[0,[0,2]]
 u=(anchors[:,[0,2]]-origin)@direction
 q=oldv[:,[0,2]]
 s=(q-origin)@direction
 h=np.interp(s,u,anchors[:,1])
 if wide is not None:
  center=origin+s[:,None]*direction
  news=(s-length/2)*factor+length/2
  v[:,[0,2]]=origin+news[:,None]*direction+(q-center)*wide
  v[:,1]=np.interp(news,u,anchors[:,1])+(oldv[:,1]-h)
  anchors[:,[0,2]]=origin+((u-length/2)*factor+length/2)[:,None]*direction
  anchors[:,1]=np.interp((u-length/2)*factor+length/2,u,np.array(p['anchorsLocal'])[:,1])
  p['widthM']*=wide;p['centerlineLengthM']*=factor;p['declaredAreaM2']*=wide*factor
 else:
  v[:,1]=np.minimum(oldv[:,1],h)+np.maximum(0,oldv[:,1]-h)*factor
  p['heightM']*=factor
 if not np.isfinite(v).all() or np.array_equal(v,oldv): raise ValueError('Unchanged/nonfinite mesh')
 a['min']=v.min(axis=0).tolist();a['max']=v.max(axis=0).tolist()
 p['originalId']=p['id'];p['id']=p['id'].replace('R14','R15');p['label']=name;p['purpose']=note
 p['anchorsLocal']=anchors.tolist()
 p['points']=anchors[[0,-1]][:,[0,2]].tolist()
 p['polylineEN']=[[data['layoutContract']['originEN'][0]+x,data['layoutContract']['originEN'][1]-z] for x,_,z in anchors]
 p['engineeringStatus']='UNKNOWN: fixed mesh derived study only; independent DEM/collision checks not established'
 p['geometryLink']='R15-landscape.glb#'+p['id']
 for k in ('centerlineMaxSampleGradePct','modeledCutM3','modeledFillM3','firstTriangle'):p.pop(k,None)
 node['name']=p['id']
g['asset']['generator']='R15 bounded deformations of fixed R14 mesh; no new survey'
j=json.dumps(g,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
(land/'R15-landscape.glb').write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
data['sourceR14ZipSHA256']=digest(src);data['sourceR14GlbSHA256']=digest(old);data['geometrySha256']=digest(land/'R15-landscape.glb');data['layoutContract']['placements']=[p for p in data['placements']];data['moderation']='推定。既存地形・R14旧層を不変に保持。実地形へのめり込み・外側地形・史実・現地採用未確認。'
write(land/'landscape-register.json',json.dumps(data,ensure_ascii=False,indent=2)+'\n')
v=read(base/'index.html')
v=v.replace('R14','R15').replace('../../../Landscape/','../../../Landscape-R15/').replace('overlay-r14.js','overlay-r15.js').replace('土木台帳CSV','R14土木台帳CSV（旧）').replace('href="../../../Landscape-R15/landscape-civil.csv"','href="../../../Landscape/landscape-civil.csv"')
write(land/'index.html',v)
v=read(base/'overlay-r14.js').replace('R14','R15').replace('../../../Landscape/','../../../Landscape-R15/').replace('window.r14Land','window.r15Land').replace('固定地形に参考景観5件を追加しました。','固定地形上でR15参考形状5件を表示しました。地形照合は未確定。')
write(land/'overlay-r15.js',v)
write(land/'render-r15.py',read(base/'render.py').replace('R14-landscape','R15-landscape').replace('R14-C-','R15-C-').replace("5123:'<u2'","5121:'u1',5123:'<u2'").replace(".reshape(-1,k)\n for node",".reshape(-1,k) / (255 if a['componentType']==5121 and a.get('normalized') else 1) if a['componentType']==5121 and a.get('normalized') else np.frombuffer(b,dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],count=k*a['count'],offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)\n for node"))
import subprocess
subprocess.run([sys.executable,'-B',str(land/'render-r15.py'),str(out/'R12'),str(land)],check=True)
for name in ('overview','site-hon-main','site-nino-main','site-moto-aux','site-sanno-edge','site-daizaki-edge'):
 assert (land/(name+'.png')).stat().st_size>1024
# Generate compact self-contained static review.
def pic(name):
 return 'data:image/png;base64,'+base64.b64encode((land/(name+'.png')).read_bytes()).decode()
title='山中城 R15｜全城域と五つの参考景観'
header='<!doctype html><html lang="ja"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>'+title+'</title><style>body{margin:auto;max-width:70rem;padding:1rem;background:#f5f0e2;color:#23291f;font:1rem/1.6 system-ui}img{width:100%;height:auto;border-radius:.55rem}figure{margin:1rem 0}p{max-width:65ch}section{border-top:1px solid #b5af9d}a{color:#12492f}</style><h1>'+title+'</h1>'
intro='<p>現況模型と既存15施設・参考接続8本をそのまま継承。以下はR14の派生メッシュをR15の表示用に調整した推定景観です。史実・通行可否・設計採用を示しません。画像は実GLBのCPU投影で、ブラウザー画面の写真ではありません。</p>'
sections='<figure><img alt="現況地形の全景と五つの観察地点" src="'+pic('overview')+'"><figcaption>全景。番号の丸印は観察地点で建築物ではありません。</figcaption></figure>'
for i,p in enumerate(data['placements'],1):
 s=p['id'].removeprefix('R15-C-').lower()
 sections+=f'<section><h2>{i}｜{html.escape(p["label"])}</h2><p>{html.escape(p["purpose"])}</p><img loading="lazy" alt="{html.escape(p["label"])}の実GLB投影" src="{pic("site-"+s)}"></section>'
write(out/'R15-Yamanaka-Static.html',header+intro+sections)
links='<p><a href="Landscape-R15/index.html">R15 全城域3D・観察・低視点</a>　<a href="Landscape/index.html">固定R14 全城域3D</a>　<a href="R15-Yamanaka-Static.html">静的版（JavaScript不要）</a>　<a href="Landscape-R15/landscape-register.json">景観来歴台帳</a></p><p>WindowsはZIPを新しいフォルダーへ展開し、START-R15.cmd。3Dは付属のローカルサーバーを利用します。</p>'
write(out/'R15-Yamanaka.html',header+links+intro+sections)
write(out/'R15-Start.html',header+links+intro)
write(out/'serve-r15.py',read(out/'serve-r14.py').replace('R14-Start.html','R15-Start.html'))
(out/'START-R15.cmd').write_bytes((out/'START-R14.cmd').read_bytes().replace(b'Landscape\\index.html',b'Landscape-R15\\index.html').replace(b'serve-r14.py',b'serve-r15.py').replace(b'R14-Yamanaka-Static.html',b'R15-Yamanaka-Static.html'))
print('new geometry:',digest(land/'R15-landscape.glb'))
