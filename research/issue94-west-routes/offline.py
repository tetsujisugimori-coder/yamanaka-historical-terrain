import base64,csv,html,json,sys
from pathlib import Path
from generate import ORIGIN
P=Path(sys.argv[1]); D=json.loads((P/'comparison.json').read_text())
G=json.loads((P/'route-geometry.json').read_text())
Q={"type":"FeatureCollection","crs":{"type":"name","properties":{"name":"EPSG:6676"}},"features":[]}
def v(r,k):return float(r[k])
for name,d in D.items():
 rows=list(csv.DictReader((P/f'route-{name}.csv').open()))
 for key,label in [('surface_z_m','試験断面'),('C_z_m','参考地形'),('A_z_m','現況地形')]:
  Q['features'].append({"type":"Feature","properties":{"candidate":name,"kind":label},"geometry":{"type":"LineString","coordinates":[[ORIGIN[0]+v(r,'local_e_m'),ORIGIN[1]+v(r,'local_n_m'),v(r,key)] for r in rows]}})
 d['profile']=[[round(v(r,k),3) for k in ('chainage_m','surface_z_m','C_z_m','A_z_m')] for r in rows]
 try:d['image']='data:image/png;base64,'+base64.b64encode((P/f'route-{name}.png').read_bytes()).decode()
 except OSError:d['image']=''
(P/'comparison-EPSG6676.geojson').write_text(json.dumps(Q,ensure_ascii=False,separators=(',',':')))
page="""<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>西ノ丸｜土橋と虎口・連絡部の構法比較</title>
<style>body{margin:auto;max-width:65em;padding:1em;font:1rem/1.6 system-ui,sans-serif;background:#171c1d;color:#f2eee6}h1{line-height:1.25}button{padding:.6em;font:inherit;color:#15191c;background:#c9ddd9;border:1px solid #fff;border-radius:6px;margin:3px}button[aria-pressed=true]{background:#f1b66a}img,svg{display:block;width:100%;background:#242930;border-radius:7px}svg{min-height:12em}.legend span{white-space:nowrap;margin-right:1em}#metrics{color:#ffe9ba}aside{border:1px solid #788684;padding:.65em;margin:1em 0}</style>
<h1>西ノ丸｜土橋と虎口の連絡部</h1>
<p>6構法を同じ端点で比較。各面・材料は施工案（C）で、史実・安全・歩行機能を示しません。観察地点の切替は前便のままです。<strong>水色の球＝観察地点（D：展示用の目印）</strong>。本ページの比較模型には球を追加していません。</p>
<aside>暫定選択：A案は部材を追加しない階段の比較台。縮尺原寸で制作しましたが、改変区域の取付けや盛土の安定が未検証のため、実際の通路としては採用しません。</aside>
<div id="tabs" aria-label="構法"></div><h2 id="label"></h2><p id="metrics" role="status"></p>
<figure><img id="render" alt=""><figcaption>実GLBと同じ採取点から生成したBlenderレンダー。既存地形を隠した構法単体表示。</figcaption></figure>
<div class="legend"><span>黄＝試験縦断（C）</span><span>緑＝元の参考地形（C）</span><span>水色線＝現況（A）</span></div>
<svg id="profile" role="img" aria-label="選択肢の縦断比較" viewBox="0 0 640 230"></svg>
<p>横軸は平面距離m、縦軸は標高m。階段の端点は別CADの蹴込面で表現します。幅内の積算値に、法面の取付け、水の流下先、現場の地耐力は含まれません。</p>
<script id="data" type="application/json">DATA</script>
<script>
const data=JSON.parse(document.querySelector('#data').textContent), tabs=document.querySelector('#tabs'), fmt=(v,n=2)=>v.toFixed(n);
function select(k){const d=data[k], g=document.querySelector('#profile');document.querySelector('#label').textContent=k+'：'+d.name;
for(const b of tabs.children)b.setAttribute('aria-pressed',b.dataset.plan===k?'true':'false');
document.querySelector('#metrics').textContent='平面 '+fmt(d.plan_m)+' m ／ 高低差 '+fmt(d.rise_m)+' m ／ 踏段 '+d.risers+'段 ／ 切土 '+fmt(d.cut_m3,3)+' m³ ／ 盛土 '+fmt(d.fill_m3,3)+' m³';
const img=document.querySelector('#render');img.hidden=!d.image; if(d.image)img.src=d.image;img.alt=k+'案 '+d.name+'の形状比較画像';
const ys=d.profile.flatMap(r=>r.slice(1)), hi=Math.ceil(Math.max(...ys)),lo=Math.floor(Math.min(...ys));const X=x=>48+x/d.plan_m*552,Y=y=>196-(y-lo)/(hi-lo)*169;
g.innerHTML='<g fill="#e7e4db" font-size="12"><path stroke="#9ca4a0" d="M48 27 V196 H600"/><text x="5" y="27">'+hi+' m</text><text x="5" y="196">'+lo+' m</text><text x="48" y="218">0 m</text><text x="548" y="218">'+fmt(d.plan_m)+' m</text></g>'+['#ebb468','#8bd2a7','#86d5f8'].map((c,i)=>'<polyline fill="none" stroke="'+c+'" stroke-width="2" points="'+d.profile.map(r=>X(r[0])+','+Y(r[i+1])).join(' ')+'"/>').join('');
document.documentElement.dataset.selected=k;}
for(const [k,d] of Object.entries(data)){const b=document.createElement('button');b.textContent=k+' '+d.name;b.dataset.plan=k;b.onclick=()=>select(k);tabs.append(b);}
select('A');
</script></html>"""
(P/'Nishinomaru-Routes.html').write_text(page.replace('DATA',json.dumps(D,ensure_ascii=False,separators=(',',':'))))

