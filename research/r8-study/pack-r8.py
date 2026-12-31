"""Deterministic R8 package: pinned R7 delivery + tracked R8 sources + pinned JS build."""
import argparse, hashlib, json, os, subprocess, tempfile, zipfile
from pathlib import Path, PurePosixPath

BASE = "f672501298500d0b71e4e13a3f802fdd545a1a96721e9a98d4a0e9dc2e3ea9e3"
ROOT = Path(__file__).resolve().parent
def digest(b):
    return hashlib.sha256(b).hexdigest()
def put(root, path, data):
    p = root / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
def pack(input_zip, output_zip, modules, head, tree):
    if digest(input_zip.read_bytes()) != BASE:
        raise SystemExit("Wrong R7 ZIP identity")
    for n,v in {"three":"0.180.0","esbuild":"0.25.12"}.items():
        if json.loads((modules/n/'package.json').read_text())['version'] != v:
            raise SystemExit(f"Wrong build dependency: {n} (expected {v})")
    with tempfile.TemporaryDirectory(prefix="yamanaka-r8-build-") as tmp, zipfile.ZipFile(input_zip) as z:
        work=Path(tmp)
        entries=[i.filename for i in z.infolist() if not i.is_dir()]
        if len(entries)!=len(set(entries)) or z.testzip():
            raise SystemExit("R7 ZIP duplicate or CRC mismatch")
        manifest={}
        for line in z.read("SHA256SUMS").decode("utf-8").splitlines():
            sha,path=line.split("  ",1)
            path=path.removeprefix("./")
            if path in manifest:
                raise SystemExit("R7 manifest duplicate")
            manifest[path]=sha
        glbs={}
        for name in entries:
            if not name.startswith("viewer/"):
                continue
            path=PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name:
                raise SystemExit("Unsafe input path")
            data=z.read(name)
            if manifest.get(name)!=digest(data):
                raise SystemExit("R7 manifest mismatch: "+name)
            put(work,name,data)
            if name.endswith(".glb"): glbs[name]=digest(data)
        # R7 is untouched; only the packaged R8 fallback changes its footer and return route.
        record=work/"viewer/records/index.html"
        html=record.read_text(encoding="utf-8")
        old_link="castle-3d-parts/pull/103\">西櫓制作記録"
        if html.count(old_link)!=1: raise SystemExit("Unmatched legacy R7 CAD anchor")
        html=html.replace(old_link,"castle-3d-parts/pull/104\">西櫓172部材版の制作記録")
        html=html.replace("<footer><p>R6 HEAD","<footer><p>この票はR7の研究値です。R8の表示GLBと142・172部材版の編集CADは別物です。<a href='../../PROVENANCE.md'>版・部材数・ハッシュの対応</a></p><p>R6 HEAD")
        html=html.replace("<main><h1>","<main><p><a id='r8-return' href='../index.html'>R8の3D画面へ戻る</a> · <a href='../../facility-register.json'>R8施設台帳（JSON）</a></p><h1>")
        html=html.replace("</body>","<script>(()=>{const a=document.getElementById('r8-return');const update=()=>{const id=location.hash.slice(1);a.href=/^y7-[a-z-]+$/.test(id)?'../index.html?facility='+encodeURIComponent(id):'../index.html';};addEventListener('hashchange',update);update();})();</script></body>")
        record.write_text(html,encoding="utf-8",newline="\n")
        sources=(ROOT/"source-files.txt").read_text(encoding="utf-8").splitlines()
        if len(sources)!=len(set(sources)) or "source-files.txt" not in sources:
            raise SystemExit("R8 source inventory mismatch")
        for name in sources:
            path=PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name or name in ("SHA256SUMS","FIXED-VERSION.json","viewer/viewer-r8.js"):
                raise SystemExit("Unacceptable R8 source path "+name)
            p=ROOT / name
            if not p.is_file() or p.is_symlink():
                raise SystemExit("Missing or invalid R8 file "+name)
            data=p.read_bytes()
            if name in glbs and digest(data)!=glbs[name]:
                raise SystemExit("R8 overwrites protected asset "+name)
            if p.suffix.lower()==".cmd": data=data.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
            put(work,name,data)
        sb=work/'viewer/scene.js'
        subprocess.run([str(modules/'.bin/esbuild'),str(sb.relative_to(work)), "--bundle","--format=iife","--minify","--legal-comments=none","--outfile=viewer/viewer-r8.js"],cwd=work,env={**os.environ,"NODE_PATH":str(modules)},check=True)
        if any(digest((work/name).read_bytes())!=sha for name,sha in glbs.items()):
            raise SystemExit("R7 protected assets changed")
        put(work,"FIXED-VERSION.json",(json.dumps({"version":"R8-study-1","head":head,"tree":tree,"r7ZipSha256":BASE,"unchangedR7Glbs":glbs},ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode())
        files=sorted(p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_file())
        put(work,"SHA256SUMS","".join(f"{digest((work/f).read_bytes())}  {f}\n" for f in files).encode())
        with zipfile.ZipFile(output_zip,"x",zipfile.ZIP_DEFLATED,compresslevel=9) as out:
            for name in sorted(files+["SHA256SUMS"]):
                i=zipfile.ZipInfo(name,(2026,12,10,0,0,0)); i.compress_type=zipfile.ZIP_DEFLATED; i.external_attr=0o100644<<16
                out.writestr(i,(work/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(output_zip, output_zip.stat().st_size, digest(output_zip.read_bytes()))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("r7_zip",type=Path);p.add_argument("output",type=Path);p.add_argument("--node-modules",type=Path,required=True)
    p.add_argument("--head",required=True);p.add_argument("--tree",required=True)
    a=p.parse_args(); pack(a.r7_zip.resolve(),a.output.resolve(),a.node_modules.resolve(),a.head,a.tree)
