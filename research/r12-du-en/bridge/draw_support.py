import html,json
from pathlib import Path
o=Path('out');j=json.loads((o/'bridge.json').read_text())
words=[]
for i,c in enumerate(j['candidates']):
 y=147+i*63; m=c['metrics']; D=lambda k:f"{m[k]*1000:.2f} mm"
 words.append(f'<rect x="48" y="{y-26}" width="744" height="54" rx="5" fill="#fffdf8" stroke="#b0b5a7"/>')
 words.append(f'<text x="63" y="{y}" font-weight="bold">{c["id"]}</text><text x="155" y="{y}">{D("maxCrownInterferenceM")} ({m["crownInterferenceCount"]})</text><text x="358" y="{y}">{D("maxPostCapInterferenceM")} ({m["postCapInterferenceCount"]})</text><text x="610" y="{y}">{m["directBearingM2"]:.4f} m²</text>')
t=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 520"><rect width="840" height="520" fill="#eef1e6"/><g font-family="sans-serif" fill="#20332c"><text x="48" y="50" font-size="25">両岸 支持座の比較｜接触と干渉は別</text><text x="137" y="100" font-size="15">石座天端の食込み（座数）</text><text x="340" y="100" font-size="15">木製短柱頂面の食込み（座数）</text><text x="599" y="100" font-size="15">直接冠部の接触</text>{''.join(words)}<text x="50" y="422" font-size="17">Dの鉛直方向（仮説）：橋面板 → 左右主桁 → 石座冠部 → 仮床付け → 地盤</text><text x="50" y="451" font-size="15">D仮床付け 0.068 m² × 4／現況地盤の支持、横拘束・滑動・転倒・地耐力は未確認</text><text x="50" y="478" font-size="15">口径：固定1 m現況TIN・局所模型。断面値は施工公差や安全証明には使わない。</text></g></svg>'''
(o/'bearing-comparison.svg').write_text(t+'\n')

