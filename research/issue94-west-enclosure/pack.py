from pathlib import Path
from base64 import b64encode
from gzip import compress
import csv,json,sys
out=Path(sys.argv[1])
s=Path(__file__).with_name("index.template.html").read_text()
labels={"west_gate_to_tower_comparison":"西木戸口から西櫓の基準点","tower_to_bridge_comparison":"西櫓から土橋の基準点","bridge_local_comparison":"土橋西側から虎口内側","inner_to_bailey_comparison":"虎口内側から西ノ丸曲輪"}
svgs=[]
for k,label in labels.items():
    rows=list(csv.DictReader((out/(k+'.csv')).open()))
    c=[float(r["C_z_m"]) for r in rows];a=[float(r["A_z_m"]) for r in rows]
    n=[float(r["distance_m"]) for r in rows]; lo=int(min(a+c));hi=int(max(a+c))+1
    def pairs(z):
        return " ".join(f"{60+620*i/n[-1]:.1f},{144-104*(j-lo)/(hi-lo):.1f}" for i,j in zip(n,z))
    svg=f"""<figure><figcaption>{label}</figcaption><svg role="img" aria-label="{label}の標高比較" viewBox="0 0 720 168" xmlns="http://www.w3.org/2000/svg"><path fill="none" stroke="#454545" d="M60 39V145H681"/><text x="60" y="19" font-size="14" fill="#235f76">A 現況</text><text x="130" y="19" font-size="14" fill="#77532f">C 推定</text><text x="16" y="44" font-size="13">{hi} m</text><text x="17" y="145" font-size="13">{lo} m</text><text x="54" y="162" font-size="13">0</text><text x="642" y="162" font-size="13">{n[-1]:.1f} m</text><polyline points="{pairs(a)}" fill="none" stroke="#235f76" stroke-width="2"/><polyline points="{pairs(c)}" fill="none" stroke="#77532f" stroke-width="2"/></svg></figure>"""
    (out/(k+'.svg')).write_text(svg[svg.index("<svg"):svg.rindex("</svg>")+6])
    svgs.append(svg)
for k,v in {"SECTIONS":"".join(svgs),"METRIC":(out/"metrics.json").read_text(),"JS":(out/"viewer.bundle.js").read_text().replace('</script','<\\/script')}.items():s=s.replace("@@"+k+"@@",v)
for mode in ["A","C"]:
    s=s.replace("@@ASSET"+mode+"@@",b64encode(compress((out/(mode+".glb")).read_bytes(),mtime=0)).decode())
    s=s.replace("@@IMG"+mode+"@@","data:image/png;base64,"+b64encode((out/(mode+".png")).read_bytes()).decode())
assert '@@' not in s
(out/"西ノ丸-観察比較.html").write_text(s)
