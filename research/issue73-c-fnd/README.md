# 西木戸口 C-FND：局所造成比較（隔離研究模型）

[山中城 #73](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/73) で所有者が暫定採用した **C案（門道・設置面の局所造成）** の制作模型です。現況地形A、既存の根拠区分「推定C」、構法比較「案A／B／C／D」は別です。今回の変更を既存地形・公開アプリ・比較元PR #74へは反映しません。

## ギャラリアで開く

1. 配布ZIPを新しいフォルダーへ展開します。
2. `index.html` のあるフォルダーで、`py -3 -m http.server --bind 127.0.0.1 8767` を起動します。
3. [http://127.0.0.1:8767/](http://127.0.0.1:8767/) を開きます。ダブルクリックで直接開く形式ではありません。ネット接続は不要です。停止はサーバーを起動した窓で Ctrl+C。
4. 「地形」で既存推定Cと暫定C1・比較C2を交互に見ます。門幅・姿勢・視点は個別に切り替えられます。断面は東西（門道）と南北（両基礎）を選べます。A/B/D構法は定性的な概念図のみです。
5. C-FNDは既存地形に別レイヤーを上書きするものではありません。局所地形だけを別表示します。QGIS編集・確認は原証拠側の `qgis/C-FND.qgz`、Blender編集・確認は `C-FND.blend`（EPSG:6676のローカル原点相対）を使います。

## 再現

固定比較元 PR #74 `1d03e0db3479427dd52c4ab27806a8d3c321c82f`（tree `571efcc5a66774dc0d6a264d1a5cbfa0449bdfb3`）の `research/issue73-viewer/prepare.mjs` と同じ固定資産を使用。元の調査資料と照合するため、[元viewer](../issue73-viewer/README.md)に従いThree.js 0.180.0と城郭パーツの両固定コミットを用意します。同一リポジトリに以下を実行し、出力先には未作成の隔離ディレクトリを指定します。

```sh
npm ci
node research/issue73-viewer/prepare.mjs . ../castle-3d-parts ../pr74-offline research/issue73-viewer/measure/comparison-summary.json
QT_QPA_PLATFORM=offscreen /usr/bin/python3 research/issue73-c-fnd/generate.py ../pr74-offline ../c-fnd-geometry --gis
blender -b -t 1 --python research/issue73-c-fnd/editable.py -- ../c-fnd-geometry
node research/issue73-c-fnd/bundle.mjs ../pr74-offline ../c-fnd-offline ../c-fnd-geometry
```

C-FNDのGLBはローカル東・上・南（m）で、基準点の地理座標系はEPSG:6676。変換は比較元固定版の `E=-191 m, N=-35 m, H=548.660 m` を回転・平行移動で使用し、D2/D4200とも一律拡縮しません。C-FNDの標高は既存推定Cに対して仮定したもので、現況測量値との差は盛土量や歴史的標高差ではありません。

* C1：座面・通路・法面を別パラメータとし、固定推定面より高くしない切土案。
* C2：同じ局所形状の候補を高めに設定し、切土・盛土を許容する対照。盛土上の支持を確定しません。
* A：掘立柱を伸ばす。根入れ、門道、横架材との関係が未確認。
* B：小規模礎石と柱長調整。荷重伝達の仮説にはなるが、斜面と扉・通路の課題を単独では解決しない。
* D：左右異高の石支持。石台だけで約3 mを埋める方針にはしない。用途を限った支持調整は別途比較可能。

測定は描画面を用いた離散姿勢・有限のメッシュに限ります。座面と仮基礎下面の幾何接触を測るもので、地中の安定層、摩擦、排水性、侵食、耐荷重、法面施工、現地の人の通行安全性を証明しません。軸受荷重経路は別資料 [重量と支持](D-SUPPORT.md)。発掘資料との比較と適用限界は [史料台帳](SOURCES.md)。連続開閉、実機Safari、史実の設置高、現地採用、本番置換は対象外です。第4〜5便は独立した組立で、西木戸口の直接接続を前提としません。

PR #68、Issue #55、Stage 3-BのHOLDは維持します。追加CIが未承認の場合はNOT_RUNとし、Draftが承認なしに解除・マージ・公開されることはありません。
