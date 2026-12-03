"""Generate the issue #73 supply inventory from clean Git clones; no writes to inputs."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('castle',type=Path);p.add_argument('yamanaka',type=Path);a=p.parse_args()
def git(root,*args): return subprocess.check_output(['git','-C',str(root),*args])
def src(commit,path): return git(a.castle,'show',f'{commit}:{path}')
def sha(b):return hashlib.sha256(b).hexdigest()
def show(commit,path):return json.loads(src(commit,path))
base='docs/stage4b'
pubs=['eaabc5fe0a2514c4fad7cdf7a51f862c1134c5bb','8f07c93ce0ed9a68dcae03d0debb5fd21ba43e6d','c2f2ed8f5170d372208d739276eb0bca4d5c110a','347137de2a9c844e27c412d1476cb881a643a828','25468a570f24f2bc0f11119332524d31e22f068c','5dc3046bc6f7ca7375a4482c98ed7164f8c37ee9','0779dbe3e3658d9c6899c43957f01ef4f8a538f8']
prs=[53,56,59,62,65,68,70]
ids=['D0','D1','YAM-WEST-GATE-SUPPORT-D2','PAL-GATE-REFERENCE-D','PAL-GATE-LOCK-REFERENCE-D','TIMBER-FLOOR-BAY-REFERENCE-D','YAM-WEST-GATE-COMPARISON-D4200']
docs=['west-gate-left.md','west-gate-wave2.md','west-gate-wave3.md','wooden-defence-wave4.md','gate-lock-wave5.md','timber-floor-bay-wave6.md','west-gate-wave7.md']
limits=['D0 輪郭試験表示のみ #66','D2の参照部材; 正式配置なし','山中城 #67・Draft #68 HOLD','山中城 #69の供給; 試験のみ','山中城 #71の供給; 試験のみ','別構造に限定; 山中城 #73 の比較対象; 西櫓位置・形式・寸法UNKNOWN','山中城 #67 正式供給; 比較設計寸法、試験のみ']
def asset(c,path,expected=None):
    b=src(c,path); h=sha(b)
    if expected is not None and h!=expected:raise ValueError(f'{c} {path}: {h} != {expected}')
    return dict(path=path,sha256=h,bytes=len(b),expected_sha256=expected)
def file_rows(c,manifest):
    doc=show(c,manifest)
    files=[]
    for k,f in doc.get('files',{}).items():
        if not isinstance(f,dict) or 'sha256' not in f:continue
        path=f.get('repository_path') or str(Path(manifest).parent/f['path'])
        files.append({'kind':k,**asset(c,path,f['sha256'])})
    return files
waves=[]
for n,c in enumerate(pubs,1):
    sha_file=f'{base}/'+('SHA256SUMS' if n==1 else f'wave{n}-SHA256SUMS')
    adir='assembly/stage4b'+('' if n==1 else f'-wave{n}')
    files=[]
    if n!=6:
        for line in src(c,sha_file).decode().splitlines():
            h,path=line.split(maxsplit=1)
            assert re.fullmatch('[0-9a-f]{64}',h)
            files.append(asset(c,path,h))
    else:
        manifest='cad/stage4b/timber-bay/timber-floor-bay.manifest.json'
        files=file_rows(c,manifest)+[asset(c,manifest)]
        sha_file=manifest
    if n==5:
        defs=show(c,'assembly/stage4b-wave4/catalog.json')['definitions'][:2]
        d=show(c,'cad/stage3c/generated/manifest.json')
        defs.append(dict(id='GATE-LOCK-01-UNLOCKED',revision='stage3c-D-unlocked',upstream_id='GATE-LOCK-01',manifest='cad/stage3c/generated/manifest.json',glb='cad/stage3c/generated/assembly.glb',glb_sha256=next(f['sha256'] for f in files if f['path']=='cad/stage3c/generated/assembly.glb'),ports=defs[-1]['ports'],motions={'pivot_m':d['pivot_m'],'bolt':d['bolt'],'poses':d['poses']}))
        ex=show(c,f'{adir}/layout.json')
    else:
        defs=show(c,f'{adir}/catalog.json')['definitions']
        ex=show(c,f'{adir}/example.json')
    for i in ex['instances']:
        assert any(d['id']==i['definition_id'] and d['revision']==i['revision'] for d in defs),i
    for d in defs:
        m=d.get('manifest')
        d['fixed_glb']=asset(c,d['glb'],d.get('glb_sha256'))
        if m:
            d['manifest_record']=asset(c,m)
            manifest=show(c,m)
            d['manifest_geom']=manifest.get('parts',[])
            d['manifest_files']=file_rows(c,m)
    commit,tree,_,accepted=git(a.castle,'show','-s','--format=%H %T %P',c).decode().split()
    assert commit==c
    accepted_tree=git(a.castle,'rev-parse',f'{accepted}^{{tree}}').decode().strip()
    waves.append(dict(wave=n,assembly=ids[n-1],castle_pr=prs[n-1],source_commit=c,source_tree=tree,accepted_head=accepted,accepted_tree=accepted_tree,same_tree=tree==accepted_tree,scope=limits[n-1],doc=f'{base}/{docs[n-1]}',unit=ex['unit'],frame=ex['frame'],instances=ex['instances'],connections=ex['connections'],definitions=defs,manifest_file=asset(c,sha_file),asset_bytes=files))
assert waves[-1]['source_tree']==waves[-1]['accepted_tree']=='45d00cf2e1d1e4bc2455baa90b2775b672bd9092'
assert waves[-1]['accepted_head']=='5e779e860d56ce369f2e82c91719e06366d4cb65'
print(json.dumps(dict(schema=1,unit_note='CAD FCStd/STEP in mm, assembly Z-up m, glTF Y-up m via (X,Z,-Y). Historical dimensions not certified.',source='public Git objects',castle_head=git(a.castle,'rev-parse','HEAD').decode().strip(), yamanaka_head=git(a.yamanaka,'rev-parse','HEAD').decode().strip(),waves=waves),ensure_ascii=False,indent=2))
