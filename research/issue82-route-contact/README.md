# 西櫓：D3からの土道・踏段の支持試験

## 範囲・結論

山中城 Issue [#82](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/82) の西櫓のみ。西木戸口の門扉軸受・排水・造成を変更しない。#85 `de97ab4ad99ffda44a3303438a26b65980611ccf` / tree `5936ebb78f524646f18253cbe4f26848ed299e20` を親とする。観測時main `b1891f33553f4c38815b3adb31984a8432831481` / tree `ece27faf32f981d481882b81b6c861b54a19c515`。#83が通路・設置を、#85が正式供給の屋根を受け持つ。旧原本は読み取り専用で扱う。本件は西木戸口 #86 調整の受入を前提にしない。公開地形・C1/B1/R5/D3・C3木柵・既存扉を触らない。

| 対象 | 区分・判断 |
|---|---|
| 西櫓架構39＋第15便屋根23 | #85で検証済の座標・寸法のまま保持。棟頂559.936 m |
| 第16便の壁・出入口・窓 | [PR #92](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/92) Draft、[供給台帳 #72](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72) 未到達。未配置 |
| 第17便梯子・床開口 | [PR #94](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/94) Draft／未供給。山中城側で重複製作しない。供給後は床開口620×590 mm、83°と掛かり、床板の派生型、下部柱に大型人体包絡が当たる既報条件を、模型の床標高・室内動線上で再検証する |
| 従来の仮基礎6・踏板19 | 保持。踏板1,000 mm幅、踏面奥行323.684 mm、蹴上180.664 mm。踏板は60 mm厚。最上段と既存床の接触を再計測 |
| 今回追加した仮支持16 | 桁2、柱6、石座6、横つなぎ2。サイト固定の案で汎用部品正本ではない |
| 現地施工・実物安全・史料 | UNKNOWN。壁の入口との取合い、柱・桁の長手方向の拘束、接合、耐力、地盤支持力は未確定 |
| 正式CI・公開 | ローカル試験とは別。予算・停止・容量・案件契約が揃うまで未実施。マージ・公開・現地配置なし |

## 選択した案と検証

- 元の19枚の非連結仮踏板は、連続する各板間に鉛直120.664 mmの隙間があり、それ自体では支持経路がない。比較は、斜面を踏板上面まで盛土（最高部は約3.36 mの土工になる）、石積のみで上げる（高い築石躯体が必要）、木製の段付桁＋局所支持の3案。端部と中間に支持を置け、地形変更が不要な**木製段付桁＋交換可能な石座の外形**を形状試験に採った。大型土工・石積は概念比較で、BRepによる土量や耐力の審査は未実施。
- OCCTのSTEP再読込で103立体、全候補5,253対のうち349近接対を検査し、体積交差なし（閾値0.0001 mm³）。38の桁・踏板接触、12の柱／石座／桁接触、4の横つなぎ接触、床への最上段接触を確認。 1 mmずれ、石座消失、正体積交差を拒否。ふところの桁と推定Cの離隔はサンプル最小20.988 mm。石座は推定面への意図的な35 mm以上の根入れ。6座の平面投影0.4374 m²は部材の占有で、切土・盛土・地形編集はすべてゼロ。構造計算は未実施。
- 76.8776 mの通路は既存の仮説経路を使用。表示地表TINと旧幅0.4 mの帯の距離は939点で57.486～75.919 mm。新表現は同じ地表への頂点色で、追加メッシュの高さオフセットはゼロ。幅1.2 mの比較測線をCSVで記録。D3境界中心の差は+0.0024 mm（凍結モデル内の中心1点、現地精度ではない）。下部接続地盤と旧階段始点の高さ差0。南の門本体、全経路の実歩行、現地の入口・沈下についての保証はない。
- 固定の現況Aと推定Cを同じ折れ線上でサンプル。A−C −6.728～−1.387 m。推定の高低を現在地表・史実と読み替えない。地表の色は演出で、土・草の割合や当時の色を確定しない。#83のD3周辺接続文脈を再使用。同じカメラ・照明で、旧リボン＋仮踏板と、新地表色＋仮支持を比較。
- CAD mm、RH X東/Y北/Z上、標高基準548.66 m。BLEND E,N,H m、GLB E,H,−N m。屋根23、旧躯体39、旧仮設25の形状変更なし。配信用1地形＋103の各境界照合は30 µm以内。地形の検査は登録ラスタと三角形ハッシュの追跡・数値照合。現在の県0.5 m原格子の取得・再照合は今回未実施。
- 環境：Work Cloud FreeCAD 1.0 / OCCT 7.8.1、GDAL Python／EPSG:6676、Blender 4.3.2、Node 24.22.3、Three.js 0.180.0、Playwright 1.56.1。Windows実機・実機Safariは未実施。

## 資産・再生成

公開Gitにはコード・数値だけ。原本・配信・画像・検証ログは別保全。まず #85 編集原本ZIPの読み戻しと #81 D3配布ZIPの `approach/` を用意。入力SHA照合前に版を混用しない。出力先は新規ディレクトリとし旧成果を上書きしない。

```sh
d=research/issue82-route-contact
PYTHONPATH=/usr/lib/freecad/lib OPENBLAS_NUM_THREADS=1 /usr/bin/python3 "$d/build.py" /abs/wave15-original /abs/fixed-81/approach /abs/new-tower
blender -b -t 4 --python-exit-code 2 --python "$d/render.py" -- /abs/new-tower
convert /abs/new-tower/stair-side-before.png -strip -quality 83 /abs/new-tower/before-thumb.jpg
convert /abs/new-tower/stair-side-after.png -strip -quality 83 /abs/new-tower/after-thumb.jpg
node "$d/bundle.mjs" /abs/new-tower /abs/new-tower node_modules/.bin/esbuild
node "$d/browser.cjs" /abs/new-tower
```

`Yamanaka-West-Tower-3D.html` はWindows Edge/Chromeで単体ダブルクリック可。ZIP展開・ローカルサーバ・ネット接続不要。ブラウザのGPU／WebGL 2が使えない場合は画像比較を表示。三次元アプリと敷地の正本ではない。
