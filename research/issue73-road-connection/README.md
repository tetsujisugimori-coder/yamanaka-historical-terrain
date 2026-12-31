# 西木戸口：城外道路の接続候補（隔離研究）

地理院の標準地図と空中写真を見比べて選んだ南西の現代道路候補T1から、旧R5のP3、階段、西木戸口門、城内側までをつないだ比較模型です。道路の車道・縁石・工事境界や利用可否を測量・承認したものではありません。旧R5と歴史地形の正本を変更せず、試作、試験は別資産です。

## ギャラリアでの閲覧
展開したフォルダー（index.html と同じ場所）で `py -3 -m http.server --bind 127.0.0.1 8773` を実行し、[127.0.0.1:8773](http://127.0.0.1:8773/) を開きます。停止は Ctrl+C。ネット接続不要です。「地形」でT1接続案・旧R5・造成前を比較、「模型」で4,200と4,600 mm、「門扉」で閉・開を切り替えます。両開きを選んでから「経路上の位置」で歩行目線を動かせます。閉扉でも視点は動きますが、通過できる意味ではありません。

## 再生成
PR #78固定版（HEAD `efe236279044cca14be31116301c1746377a600e`、tree `7a88a9b6a6ef4aaa5240f16f32f5357a55a82d07`）のオフラインZIPと編集原本ZIPを、別々の未作成ディレクトリーに展開して各 `contents.SHA256SUMS` を照合します。[PR #78の再現手順](../issue73-west-approach/README.md)も参照。本ディレクトリーで以下を実行します。出力先は新規です。
```sh
OPENBLAS_NUM_THREADS=1 /usr/bin/python3 generate.py PRIOR EDITABLE/model GEN
/usr/bin/python3 verify.py PRIOR EDITABLE/model GEN
node bundle.mjs PRIOR GEN VIEWER
QT_QPA_PLATFORM=offscreen /usr/bin/python3 editable.py gis GEN QGIS
PYTHONPATH=/usr/lib/freecad-python3/lib /usr/bin/python3 editable.py cad GEN CAD
blender -b -t 2 --python-exit-code 1 --python editable.py -- blender GEN BLEND PRIOR
/usr/bin/python3 figures.py GEN FIGURES
```
QGISはQGZと隣接のラスタ・GPKGを一緒に展開。座標はEPSG:6676、GLB東／上／南、Blender東／北／上、FreeCAD／STEPはローカルmm。土工量は0.125 m比較グリッドの積分で、領域外の1 m DEMへの移行帯を基準面に含め、今回の造成分だけを計上。模型上の形状や座標を現地舗装面、戦国期の道、実物の安全証明とはしません。
