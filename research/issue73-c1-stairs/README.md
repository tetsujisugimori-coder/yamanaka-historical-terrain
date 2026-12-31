# 西木戸口 C1階段比較｜Issue #73

現況A、既存推定C、局所造成C1/C2、今回の派生面B1–B4は別資産。第8便の正本は無改変。B1は次の制作候補であり、通行成立・採用の判定ではない。

## 開き方
配布ZIPを展開し、index.htmlと同じ場所で `py -3 -m http.server --bind 127.0.0.1 8768` を実行。[127.0.0.1:8768](http://127.0.0.1:8768/) を開く。ネット接続不要。終了はCtrl+C。切替は「地形」でB1–B4・C1/C2・既存C・現況A、「模型」で4,200 mm／4,600 mm、「門扉」「視点」で閉・片開・両開および東西/側面/俯瞰。「断面」には参照断面と、縦断面時に選択階段が別に表示される。地形座標は比較元に従い、EPSG:6676、原点=(44671.121277226666,−93513.07235405142,548.660)、単位m。GLB軸は東/上/南、Blender軸は東/北/上。

## 再現
固定PR #76 HEAD `02132743c5b6c44acfaee695b9ed22e1d3d47cee`、tree `4750e49020327a93414cc7ea21dd9daea5ecab6b` 。元のオフライン配布物を [C-FND手順](../issue73-c-fnd/README.md) で再構築、または保全済みZIPを別領域へ展開し `sha256sum -c contents.SHA256SUMS` を行う。次の出力先には未作成ディレクトリーを指定する（画像ファイル名も新規）。
```sh
/usr/bin/python3 generate_stairs.py PRIOR GENERATED
/usr/bin/python3 verify.py PRIOR GENERATED
node bundle.mjs PRIOR GENERATED OFFLINE
QT_QPA_PLATFORM=offscreen /usr/bin/python3 gis.py PRIOR GENERATED QGIS
blender -b -t 3 --python-exit-code 1 --python render.py -- PRIOR GENERATED BLENDER
python section.py PRIOR GENERATED BLENDER/longitudinal-section.svg
# 別ターミナルで OFFLINE の HTTP サーバーを起動。Playwright がある再現環境で：
node test-browser.cjs PNG_DIR http://127.0.0.1:8768/
```
CAD検査器 `native.py WAVE8_EXPORT NATIVE_OUTPUT GENERATED/stairs.json` はFreeCAD 1.0ライブラリを使う。実施時は `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/lib/freecad-python3/lib /usr/bin/python3 native.py WAVE8_EXPORT NATIVE_OUTPUT GENERATED/stairs.json` を使用。QGISは `C1-stairs.qgz` と隣接レイヤーを一緒に開く。QGISのラスタは125mmメッシュの頂点をピクセル中心に置いた表示用派生で、測量原本ではない。Blenderは4,200 mm・開放姿勢のB1のみ。足元の支持、土留め・排水機能を保証しない。
