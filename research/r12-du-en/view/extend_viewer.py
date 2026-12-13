#!/usr/bin/env python3
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('viewer',type=Path);d=p.parse_args().viewer
s=(d/'viewer-r9.js').read_text()
anchor='let y=t_({T:tu,scene:Tn,go:Ni,draw:Ui,views:ss,loadGLB:U'
assert s.count(anchor)==1
s=s.replace(anchor,'window.startR12?.({T:tu,scene:Tn,draw:Ui,camera:pi,controls:Oc,go:Ni,views:ss,getView:()=>bt,loadGLB:U});'+anchor,1)
# Local comparison always loads the same current 1 m tile as the fixed honmaru close view.
orig='F=bt==="honmaru"';assert s.count(orig)==1
s=s.replace(orig,'F=(bt==="honmaru"||bt==="r12-bridge-view")',1)
(d/'viewer-r12.js').write_text(s)
h=(d/'r10.html').read_text()
extra='''<section id="r12-controls"><h2>R12 追加比較（未採用）</h2><div><button id="r12-layer" aria-pressed="false">新規参考景観C</button> <label>橋の模型 <select id="r12-bridge"><option value="">選択なし</option><option value="BR-A">A案</option><option value="BR-B">B案（R11）</option><option value="BR-C">C案（R11）</option><option value="BR-D">D案（R12）</option></select></label> <label>新規景観の観察点 <select id="r12-area"><option value="">選択なし</option><option value="r6-kitanomaru">北ノ丸</option><option value="r6-sannomaru">三ノ丸</option><option value="r6-daizaki">岱崎出丸</option></select></label> <button id="r12-bank-layer" aria-pressed="false" disabled>D案の仮造成</button> <button id="r12-seat" aria-pressed="false">支持座を強調</button> <button id="r12-clear">追加層を消して全景へ</button></div><p id="r12-world-state" role="status"></p><p>全景での丸印は展示マーカーD。新規景観Cの細部は観察点から。粗い全景地形を接地判定には使用しません。安全性、位置、旧道は確定しません。</p><a href="../../R12-山中城.html#bridge">両岸断面・数値を表示</a></section>'''
h=h.replace('</head>','<style>#r12-controls{padding:1rem;background:#f5edd9;color:#243327}#r12-controls button,#r12-controls select{min-height:44px;color:#243327;background:#fff8e9;border:1px solid #786c50;border-radius:6px;padding:5px 8px;font:inherit}#r12-controls div{display:flex;flex-wrap:wrap;gap:8px;align-items:center}#r12-controls button[aria-pressed=true]{background:#d5e1c8}</style></head>')
h=h.replace('viewer-r9.js','viewer-r12.js').replace('<script src="viewer-r12.js" defer></script>','<script src="overlay-r12.js" defer></script><script src="viewer-r12.js" defer></script>')
h=h.replace('<script src="../r9/overlay.js" defer></script>',extra+'<script src="../r9/overlay.js" defer></script>')
# Use a fixed view control adjacent to the other controls, as required by Ni's label contract.
pos=h.index('</nav>')
h=h[:pos]+'<button id="r12-focus" data-view="r12-bridge-view" disabled>R12橋（同一視点）</button>'+h[pos:]
# make sure the texture and the 1 m tile are ready before allowing bridge selection.
h=h.replace('<select id="r12-bridge">','<select id="r12-bridge" disabled>')
s=(d/'viewer-r12.js').read_text()
key='window.archive.honmaru={count:Nn(h),file:D.file,source:D.source??null}'
assert s.count(key)==1
s=s.replace(key,key+',document.getElementById("r12-focus").disabled=false,document.getElementById("r12-bridge").disabled=false',1)
(d/'viewer-r12.js').write_text(s)
(d/'r12.html').write_text(h.replace('</title>','／ R12追加比較</title>',1))
(d/'overlay-r12.js').write_text((Path(__file__).resolve().parent/'overlay.js').read_text())
