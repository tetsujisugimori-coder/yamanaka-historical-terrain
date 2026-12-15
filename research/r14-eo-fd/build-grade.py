from pathlib import Path
import json,html
d=json.loads(Path('R14-East-Study.json').read_text());c=d['candidates']
def plot(data,title):
 X=[v[0] for _,_,pts in data for v in pts];Y=[v[1] for _,_,pts in data for v in pts]
 x0,x1,y0,y1=min(X),max(X),min(Y),max(Y)
 f=lambda x,y:f'{24+550*(x-x0)/(x1-x0 or 1):.1f},{163-115*(y-y0)/(y1-y0 or 1):.1f}'
 return '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="'+title+'" viewBox="0 0 600 194"><title>'+title+'</title><rect width="600" height="194" fill="#f2f5ef"/><text x="20" y="25" font-size="18">'+title+'</text>'+''.join(f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{" ".join(f(*p) for p in pts)}"/>' for _,color,pts in data)+f'<text x="20" y="184" font-size="13">x [{x0:.2f}, {x1:.2f}] m / y [{y0:.2f}, {y1:.2f}] m ｜灰=現況・緑=造成・青=右縁</text></svg>'
sections={}
for k,v in c.items():
 rs=v['rows'];p=v['profile']
 sections[k]=[
 plot([('', '#374',[(r[3][0],-r[3][1]) for r in rs]),('', '#369',[(r[-4][0],-r[-4][1]) for r in rs])],k+' 平面（北が上）'),
 plot([('', '#666',[(s,z) for s,z,*_ in p]),('', '#374',[(v[0],v[2]) for v in p])],k+' 縦断（中心線）'),
 plot([('', '#666',[(r[5],r[2]) for r in rs[-1]]),('', '#374',[(r[5],r[3]) for r in rs[-1]])],k+' 終端横断（幅方向）')]
 for name,sv in zip(('plan','profile','section'),sections[k]):Path(f'{k}-{name}.svg').write_text(sv+'\n')
static=''.join(sections['E5-CANT'])
Path('R14-East-Static-Figures.html').write_text(static)
template='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>山中城 R14 土木設計工房</title><style>body{margin:1rem auto;max-width:58rem;padding:0 1rem;background:#f8faf4;color:#17251c;font:1rem/1.55 system-ui}svg{width:100%;display:block;margin:1rem 0}input,button,select{font:inherit;margin:.3rem;padding:.3rem}pre{white-space:pre-wrap}output{display:block}label{display:inline-block}</style>
<h1>山中城 R14 土木設計工房</h1><p id="ready">操作未初期化。静的版もご利用ください。</p><noscript>JavaScriptなしでは操作できません。R14-Yamanaka-Static.html をご利用ください。</noscript>
<h2>固定候補・変更不可</h2><label>比較 <select id="candidate"><option>E5-CUT</option><option>E5-FILL</option><option>E5-MIX</option><option selected>E5-CANT</option></select></label><output id="metrics"></output><div id="fixed"></div>
<h2>独立した仮設計</h2><p>仮想断面・概算です。固定候補やR12のファイルには書き込みません。</p><form id="form"><label>幅 (m) <input id="wide" type="number" min=".5" max="3" step=".1" value="1.2" required></label><label>延長 (m) <input id="len" type="number" min=".5" max="10" step=".1" value="2.8" required></label><label>横断勾配 (%) <input id="cant" type="number" min="-25" max="25" value="6" required></label><label>設計縦断勾配 (%) <input id="long" type="number" min="-40" max="40" value="-14" required></label><button type="reset">初期値</button><button id="export" type="button">仮設計JSON保存</button></form><output id="result"></output><div id="sandbox"></div>
<script>
const ds=__DATA__, figs=__FIGS__, el=x=>document.getElementById(x);
function fixed(){let k=el("candidate").value,m=ds[k].metrics;el("metrics").textContent=`最大縦断 ${m.maxLocalGradePct.toFixed(2)}% ／ 最大横断 ${m.maxCrossPct.toFixed(1)}% ／ 終端（元地形）${m.endTerrainGapMm.toFixed(1)} mm ／ 終端（造成面）${m.endPreparedGapMm.toFixed(1)} mm ／ 切土 ${m.cutApproxM3.toFixed(3)} m³・盛土 ${m.fillApproxM3.toFixed(3)} m³。模型上の端を合わせた値で、法面・排水口・実地通行性は未成立。`;el("fixed").innerHTML=figs[k].join("");}
let record;
function trial(){record=null;el("export").disabled=true;el("sandbox").replaceChildren();if(!el("form").checkValidity()){el("result").textContent="入力範囲外。計算・保存は保留。";return;}
let [w,l,c,g]=["wide","len","cant","long"].map(k=>+el(k).value),cut=0,fill=0;const gs=-.10,cs=.19;
for(let i=0;i<40;i++)for(let j=0;j<40;j++){let x=l*(i+.5)/40,q=w*((j+.5)/40-.5),dz=.06+x*(g/100-gs)+q*(c/100-cs);cut+=Math.max(0,-dz)*w*l/1600;fill+=Math.max(0,dz)*w*l/1600;}
record={version:"R14",provenance:"SYNTHETIC",w,l,c,g,cut,fill};el("export").disabled=false;el("result").textContent=`概算切土 ${cut.toFixed(3)} m³ ／ 盛土 ${fill.toFixed(3)} m³（仮想地形）`;
function diagram(name,a,b,s){return `<svg role="img" aria-label="${name}" viewBox="0 0 500 130"><title>${name}</title><rect width="500" height="130" fill="#eef3e9"/><text x="15" y="22">${name}</text><path d="M20,${a[0]} L480,${a[1]}" stroke="#666" stroke-width="3"/><path d="M20,${b[0]} L480,${b[1]}" stroke="#375" stroke-width="3"/><text x="15" y="122">${s}</text></svg>`;}
el("sandbox").innerHTML=diagram("仮設計 平面（比率表示）",[62-w*10,62-w*10],[62+w*10,62+w*10],w+" m × "+l+" m")+diagram("仮設計 縦断",[60,60+l],[57,57-l*g*.1],g+"% ／ 灰:仮想地形、緑:設計")+diagram("仮設計 終端横断",[68+w*5,68-w*5],[59+w*c*.1,59-w*c*.1],c+"% ／ 灰:仮想地形、緑:設計");}
el("candidate").addEventListener("change",fixed);el("form").addEventListener("input",trial);el("form").addEventListener("submit",e=>e.preventDefault());el("form").addEventListener("reset",()=>setTimeout(trial,0));
el("export").onclick=()=>{if(!record)return;const a=document.createElement("a");const u=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:"application/json"}));a.href=u;a.download="R14-Synthetic-Design.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};fixed();trial();el("ready").textContent="JavaScript起動済み・初期化済み（オフライン）";
</script></html>'''
Path('R14-Civil-Workshop.html').write_text(template.replace('__DATA__',json.dumps({k:{'metrics':v['metrics']} for k,v in c.items()},ensure_ascii=False)).replace('__FIGS__',json.dumps(sections,ensure_ascii=False)))
