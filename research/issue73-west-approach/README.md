# 西木戸口 城外から城内へ
オフライン比較・固定資産とは別の研究派生。R5を暫定表示。史実、実物強度、地盤・排水性能、現地配置の受入は行わない。操作メニューで地表、4,200／4,600、開閉姿勢、視点を変更できる。
Windowsでは展開フォルダー内で `py -3 -m http.server --bind 127.0.0.1 8772`、ブラウザーで http://127.0.0.1:8772/ 。ネット不要。停止は Ctrl+C。

## 再現（異なる新規出力先のみ）
[先行の階段比較](../issue73-c1-stairs/README.md)と[C-FND](../issue73-c-fnd/README.md)を使い、PR74のオフライン組（PR74）、PR77のオフライン組（PR77）を固定資産から生成する。入力のC1、B1、DEM1A、各門部品はSHA-256比較。第三者原図を収録しない。
```sh
/usr/bin/python3 generate.py PR74 PR77 GENERATED
/usr/bin/python3 verify.py PR74 PR77 GENERATED
node bundle.mjs PR77 GENERATED VIEWER
MPLCONFIGDIR=/tmp/yamanaka-plot /usr/bin/python3 survey.py GENERATED FIGURES
QT_QPA_PLATFORM=offscreen /usr/bin/python3 editable.py gis GENERATED GIS
PYTHONPATH=/usr/lib/freecad-python3/lib /usr/bin/python3 editable.py freecad GENERATED CAD
blender -b -t 2 --python-exit-code 1 --python editable.py -- blender GENERATED BLEND
# VIEWER をローカル HTTP 配信。ブラウザーは Playwright とその固定ランナーを事前に配置。
node browser.cjs PNG http://127.0.0.1:8772/ chromium
node browser.cjs WEBKITPNG http://127.0.0.1:8772/ webkit
```
座標の原点と測定結果は [RESULTS.md](RESULTS.md)、史料と適用限界は [HISTORY.md](HISTORY.md)。QGISはQGZと隣接ラスタ・GPKGを同じフォルダーに展開。Blender模型はメートル、FCStd／STEPはミリメートル。版の違うSLSQP等では軌道高が微小変動することがあるため、ハッシュは今回の固定出力と版を確認して使う。
