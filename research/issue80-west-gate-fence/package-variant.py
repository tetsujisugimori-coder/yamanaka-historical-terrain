from pathlib import Path
import sys, json, hashlib, shutil
m,out=map(Path,sys.argv[1:3])
out.mkdir(exist_ok=True,parents=True)
names=['C1','C2','C3','D1','D2','D3','D4']
if (m/'placements.json').exists():
    data=json.loads((m/'placements.json').read_text())
    opts={'adopted':data['selected_fence'],'notes':{k:v['title']+'。'+('比較展示のみ。' if k!=data['selected_fence'] else '参考採用案。簡易木戸は追加しません。') for k,v in data['variants'].items()},'doorOnly':True}
else:
    opts={'adopted':'BASE','notes':{}}
def checksum(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a={'sourceD3':{'sha256':'891c238cce865b25c3ed08452099c57d3ec1fbf12b813a185f73c74222200634'},'adopted':opts['adopted'],'notes':opts.get('notes',{}),'models':{}}
for k in names:
    p=m/(k+'.glb')
    if not p.is_file(): continue
    shutil.copy2(p,out/p.name)
    a['models'][k]={'sha256':checksum(p),'sizeBytes':p.stat().st_size,'doorOnly':k in ('D1','D2','D3') and opts.get('doorOnly',True)}
(out/'assets.json').write_text(json.dumps(a,indent=2,ensure_ascii=False)+'\n')
