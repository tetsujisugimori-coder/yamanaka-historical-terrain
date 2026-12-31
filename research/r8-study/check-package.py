"""Read independent archives directly, reconcile CRC, exact ZIP inventory, and protected input bytes."""
import argparse, hashlib, json, zipfile
from pathlib import PurePosixPath
h=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser()
p.add_argument("r8");p.add_argument("r7");p.add_argument("r6")
p.add_argument("--head",required=True);p.add_argument("--tree",required=True)
a=p.parse_args()
def examine(z):
    files=[x.filename for x in z.infolist() if not x.is_dir()]
    assert len(files)==len(set(files)) and z.testzip() is None
    sums={}
    for line in z.read("SHA256SUMS").decode().splitlines():
        value,path=line.split("  ",1);path=path.removeprefix("./")
        assert path not in sums and not PurePosixPath(path).is_absolute() and ".." not in PurePosixPath(path).parts,path
        sums[path]=value
    assert set(sums)==set(files)-{"SHA256SUMS"},(set(sums)-set(files),set(files)-set(sums))
    for path,value in sums.items():
        assert h(z.read(path))==value,path
    return len(files)
with zipfile.ZipFile(a.r8) as z, zipfile.ZipFile(a.r7) as old, zipfile.ZipFile(a.r6) as older:
    ident=json.loads(z.read("FIXED-VERSION.json"))
    assert ident["head"]==a.head and ident["tree"]==a.tree
    assert {name:h(old.read(name)) for name in old.namelist() if name.endswith(".glb") and name.startswith("viewer/assets/")}==ident["unchangedR7Glbs"]
    for name in ident["unchangedR7Glbs"]:
        assert z.read(name)==old.read(name),name
    protected=[n for n in older.namelist() if n.startswith("viewer/assets/") and n.endswith(".glb")]
    for n in protected:
        assert z.read(n)==older.read(n),n
    assert len(protected)==26 and len(ident["unchangedR7Glbs"])==33
    assert z.read("viewer/index.html").find(b"viewer-r8.js")>=0
    print(json.dumps({"crcEntries":examine(z),"r7GlbExact":len(ident["unchangedR7Glbs"]),"r6GlbExact":len(protected)}))
