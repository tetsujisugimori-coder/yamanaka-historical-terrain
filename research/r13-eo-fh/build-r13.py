from pathlib import Path
template=Path('Castle-Path-Design-Studio.html').read_text()
data=Path('Actual-East-Study.json').read_text().replace('<','\\u003c')
panel=Path('actual-panel.html').read_text().replace('__R13_DATA__',data)
needle='<main>'
assert template.count(needle)==1
Path('R13-Yamanaka.html').write_text(template.replace(needle,needle+panel),encoding='utf-8')
