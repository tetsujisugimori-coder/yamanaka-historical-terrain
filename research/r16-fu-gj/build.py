import json,csv,html,base64,pathlib
p=pathlib.Path('/tmp/r16-portal'); m=pathlib.Path('/tmp/r16-model'); old=m/'exact'; e=pathlib.Path('/tmp/r16-east')
def img(f,alt):
 return f'<img alt="{alt}" loading="lazy" src="data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()}">'
reg=json.loads((old/'Landscape-R15/landscape-register.json').read_text())
rows=list(csv.DictReader((e/'R16-East.csv').open()))
r7=json.loads((old/'R12/previous/viewer/facilities-r7.json').read_text())
names={row['id']:row['name'] for row in r7['facilities']}
facs=[(id,names[id]) for id in reg['protectedFacilityIds']]
nav=''.join(f'<li><a href="#{key}">{n}</a> <code>{key}</code></li>' for key,n in facs)
table=''.join('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in [r['id'],f"{float(r['max_sampled_terminal_mm']):.1f}",f"{float(r['extension_cut_m3']):.3f}",f"{float(r['extension_fill_m3']):.3f}",r['outfall']])+'</tr>' for r in rows)
css='body{font:1rem/1.6 system-ui;background:#edf4ef;color:#122a22;margin:auto;padding:1rem;max-width:66rem}h1,h2,code{overflow-wrap:anywhere}section,aside{padding:1rem;background:#fff;margin:1rem 0;border-radius:.7rem}img{width:100%;height:auto}figure{margin:.5rem 0}a,button,select{font:inherit}a{color:#174d40}a:focus-visible,select:focus-visible{outline:3px solid #174d40}table{border-collapse:collapse}th,td{padding:.4rem;border-bottom:1px solid #a3b8ad}.scroll{overflow:auto}nav ul{columns:2}@media(max-width:550px){nav ul{columns:1}}'
for static in (True,False):
 s=f'<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>山中城R16</title><style>{css}</style><main id="top"><h1>山中城R16：全景と接合</h1><p>参考景観・限定検証。現地採用、構造安全性、史実は未認定。A 現況／B 根拠あり／C 推定／D 演出／UNKNOWN 不明。</p><p>{"静的版。操作版は R16-Yamanaka.html を開く。" if static else "<a href=R16-Yamanaka-Static.html>静的版</a> ／ <a href=R15/R15-Start.html>固定R15の3D入口（別添R15を配置した場合）</a>"}</p><section><h2>全城域俯瞰</h2>{img(old/"Landscape-R15/overview.png","固定R15の全景レンダー")}<p>画像：固定R15の実モデル投影。R16新規全域改変を示さない。</p><nav aria-label="施設"><ul>{nav}</ul></nav><p>継承した参考接続：{", ".join(reg["protectedRouteIds"])}。通行可能を示しません。</p></section>'
 images={'y7-honmaru':'hon-main','y7-ninomaru':'nino-main','y7-motonishi-yagura':'moto-aux','y7-sannomaru':'sanno-edge','y7-daizaki':'daizaki-edge'}
 for key,n in facs:
  s+=f'<section id="{key}"><h2>{n}</h2><p>ID <code>{key}</code>：R15固定台帳を継承。新たな歴史認定なし。</p>'
  if key in images:s+=img(old/f'Landscape-R15/site-{images[key]}.png',f'固定R15 {n}の投影')+'<p>固定R15の推定Cレイヤー。</p>'
  if key=='y7-ninomaru':
   s+=f'<figure>{img(m/"R15-Ninonomaru.png","二ノ丸R15元形状")}<figcaption>R15：元形状</figcaption></figure><figure>{img(m/"R16-Ninonomaru.png","二ノ丸R16局所候補")}<figcaption>R16：接合の局所修正候補、同じ視点。描画欠けの原因認定ではない。</figcaption></figure>'
  s+='<a href="#top">全景へ戻る</a></section>'
 s+=f'<section><h2>東岸：端部角度・非対称造成</h2><p>固定R15表示地形派生。今次の測定は全幅49点、排水先UNKNOWN。最小値だけで採用しない。</p><div class="scroll"><table><thead><tr><th>案</th><th>最大差 mm</th><th>切土 m³</th><th>盛土 m³</th><th>排水先</th></tr></thead><tbody>{table}</tbody></table></div></section>'
 phases=['自然地形候補（現況DEMから復元していない）','曲輪の造成を説明','切土と盛土を説明','堀と土塁を説明','通路を説明','柵と施設を説明','参考完成景観']
 s+=f'<section><h2>築城過程（説明上の仮説）</h2><p>並行・改修の可能性を排除しない。地形の実年代や順序は不明。</p>'
 if static:s+='<ol>'+''.join(f'<li>{x}</li>' for x in phases)+'</ol>'
 else:
  s+='<label>段階 <select id="phase">'+''.join(f'<option>{x}</option>' for x in phases)+'</select></label><svg id="phase-view" width="100%" viewBox="0 0 420 150" role="img" aria-label="施工段階の模式図"><path d="M0 140L60 120L125 70L230 63L315 105L420 130" fill="none" stroke="#466754" stroke-width="5"/><g id="schematic"></g></svg><p>模式図：実測地形・史実の施工工程ではありません。</p><output id="phase-output" aria-live="polite">'+phases[0]+'</output>'
 s+='</section><section><h2>設計図書・制作ノート</h2><p>共通キーは施設ID＋地形版＋モデル版＋根拠区分。図書・数量・モデルは同じ版で照合し、建築CAD正本は変更しない。</p></section></main>'
 if not static:s+="<script>const p=document.querySelector('#phase');p.addEventListener('change',()=>{document.querySelector('#phase-output').textContent=p.value;const marks=['','<rect x=\"122\" y=\"68\" width=\"115\" height=\"18\" fill=\"#78966a\"/>','<path d=\"M112 77L242 75L280 110L94 110Z\" fill=\"#ad8665\"/>','<path d=\"M78 116L97 134L118 112M295 111L318 139L342 118\" stroke=\"#97613f\" stroke-width=\"6\" fill=\"none\"/>','<path d=\"M130 75L230 75L296 112\" stroke=\"#694c35\" stroke-width=\"8\"/>','<rect x=\"160\" y=\"40\" width=\"45\" height=\"34\" fill=\"#5e5143\"/>','<path d=\"M70 125L130 78H224L350 125\" stroke=\"#765739\" fill=\"none\"/><rect x=\"157\" y=\"40\" width=\"48\" height=\"38\" fill=\"#415647\"/>'];document.querySelector('#schematic').innerHTML=marks[p.selectedIndex]});</script>"
 (p/('R16-Yamanaka-Static.html' if static else 'R16-Yamanaka.html')).write_text(s)
