# 西木戸口の最終調整（参考景観・隔離試験）
対象：山中城 Issue #84、基準 Draft #81 固定 877675c8ea71a7bdfad5c5ab04971b083fa571a5 / 70870a8037c4ff726f33c9674cf6ab52a456288c。C1、B1、R5、D3、D4200、C3（原寸柵2区画・14部材、簡易木戸なし）を継承。旧GLBも元のまま。入口から門と城内までの参考景観を保持し、排水末端だけ局所の比較案として変更した。

- [固定版・保全・正式CI](ACCEPTANCE.md)
- [連続開閉と故障対照](OPENING.md)（再接続後の再実行を区別）
- [排水の新旧断面](drain-profile.svg)／[原データ](drain-report.json)／[独立照合](drain-rerun.json)
- [D4200の鉛直支持](D-AXIAL-SUPPORT.md)・[他城との比較](H-COMPARISON.md)
- 西櫓は [別Draft #85](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/85)、上流 #83 上のP0/F4試験。第15便の正式供給屋根のみ追加、壁・梯子は未供給で使わない。

排水は、旧D3末端2区間の247.7%・120.5%を、北向きに回す3.939 m、設計線21.8–56.6%の局所比較に置換して見せる。変更は105頂点（298三角形）、影響三角形面積2.328 m²、切土0.2556 m³・盛土0、格子最大切土0.522 m。現在の通路・階段・門前平場は不変（物理的な安全性・滞留全域は未判定）。変更頂点は旧通路中心から0.908 m以上。計画線末端標高541.267 m、三角形面はそこから約31.5 mm下。新経路の中心線下の三角形面に、記録点の間隔で正方向の上がりなし。流量、侵食、石・土留め、出口以後の水経路と現地の排水権限はUNKNOWN。土と石張り相当は同じ切土上の**表示比較**で、石を使う歴史や施工仕様を採用しない。急斜面への分散排水・局所石積みは研究候補に留める。

Windows：配布ZIPを展開し、PowerShellで `py -3 -m http.server --bind 127.0.0.1 8776` → `http://127.0.0.1:8776/`。固定D3に戻せる。PC画面での切替を優先、実機SafariはNOT_TESTED。表示用の中心線や基準縦断は計画を証明しない。

## 再生成・環境
Work Cloud Debian 13、FreeCAD/OCC、Python/Numpy/GDAL、QGIS、Blender、Three.js。元の本人限定#81 portable/編集ZIPを別所に展開し、照合ハッシュを確認。以下の引数は手元のディレクトリに読み替える。
- `/usr/bin/python3 drain-fit.py /path/to/repo /path/to/base-off /path/to/base-original /new/out`
- `python assemble-viewer.py /path/to/base-off /new/out /new/viewer`
- `QT_QPA_PLATFORM=offscreen /usr/bin/python3 editable.py qgis /new/out /new/edit`
- `blender -b --python-exit-code 2 --python editable.py -- blender /new/out /new/edit`
- CAD証拠と限定検査の実行法はOPENINGを参照。排水の編集レイヤーはQGIS EPSG:6676、GLBは東・上・南、Blenderは東・北・上。元の全域地形を置き換えず、必要な局所だけ生成。履歴・作業ログと大容量原物は個人保全票で紐付け、Gitには公開可能なソース・検証台帳だけを置く。Work Cloudの再接続で未保存の初回一時原本は失い、固定入力から再生成。初回D原JSON・Blender原本の独立測定は未回収、Dの記録と切断後の再検査を混同しない。
