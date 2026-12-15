import json,csv,sys,re
from pathlib import Path
from html import escape as E
p=Path(sys.argv[1]); g=p/'grade'; l=p/'land/out'; r=p/'root'
rows=list(csv.DictReader((g/'R14-East-Study.csv').open(encoding='utf-8-sig')))
def f(row,k,n):
 try:return f'{abs(float(row[k])):.{n}f}'
 except (TypeError,ValueError,KeyError):return '—'
cols=[('lengthM',2),('maxLocalGradePct',2),('maxCrossPct',2),('endTerrainGapMm',1),('endPreparedGapMm',1),('cutApproxM3',3),('fillApproxM3',3)]
summary='<p>固定したR12の1m地形・EPSG:6676で比較。工房では固定候補を変更せず、仮設計だけを動かします。地表差は橋端の段差とは別の量です。</p><div class="table" role="region" tabindex="0" aria-label="東岸候補の比較表"><table><caption>同一地形上の候補比較（横にスクロールできます）</caption><thead><tr>'+''.join(f'<th scope="col">{t}</th>' for t in ['案','距離 m','最大縦断 %','最大横断 %','現況終端差 mm','造成内終端差 mm','切土 m³','盛土 m³'])+'</tr></thead><tbody>'
for row in rows:
 summary+=f'<tr><th scope="row">{E(row["id"])}</th>'+''.join('<td>'+f(row,k,n)+'</td>' for k,n in cols)+'</tr>'
summary+='</tbody></table></div><p>—＝未算定または同一尺度に換算しない項目（E3は踏段）。R13の「約240→70 mm」はE3とE4の比較で、E2の値は約246 mmです。E5の造成内0 mmは同じ面に設計した結果で、終端の外側、支持面、木の干渉、歩行安全、排水先は別途検証が必要です。</p><p class="notice">参考候補は曲線を保ったE5-MIX。法面を納めるため切土・盛土の範囲を延ばす必要があります。比較断面の片側6cmは計算上の端部処理で、施工可能な法面ではありません。現地案には採用しません。</p>'
svg=g/'R14-East-Static-Figures.html'
if svg.exists(): summary+='<details><summary>平面・縦断・横断（E5-CANTの比較図）</summary>'+svg.read_text()+'</details>'
(r/'compare.html').write_text(summary)
land=json.loads((l/'landscape-register.json').read_text())
notes='<p>現況等高形状は従来層。新規は曲輪での使われ方を比較する推定Cの断片で、城内全体の歴史的な道筋ではありません。</p><ul>'
for a in land['placements']:
 notes+=f'<li><strong>{E(a["label"])}</strong>　<code>{E(a["id"])}</code></li>'
notes+='</ul>'
for x in sorted(l.glob('*plan-profile.svg')):
 notes+=f'<details><summary>{E(x.stem.removesuffix("-plan-profile"))} の平面・縦断</summary>{x.read_text()}</details>'
(r/'landnotes.html').write_text(notes)
