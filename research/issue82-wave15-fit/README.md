# 山中城西櫓：第15便正式供給屋根との原寸試験
Issue #82 / PR #83 の固定版 `4d0aedaa66f4052ee6a1598e28a1e34d83689fa3`, tree `144ec25dd21add6252e047af880859a34b4ae6bf` から派生する独立試験。旧模型を変えず、[正式供給票 #72](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7438785238)の城郭パーツ第15便 `dc80e28e1753c19680dfc91c24193ebf18e514f5`／tree `1083fca313c022a44be1774faff0ae3fd6754a31` を無拡縮で適用。旧仮屋根の重ね置きを避け、原本は維持した。城郭パーツ第16/17便は正式供給されていないので、本試験に壁や梯子を混ぜない。正式配置・採用ではない。

- P0（E −131 m、N 7 m）原点と方位、推定CのF4設置方式、支持6箇所、仮踏段19を継承。柱芯2.10 m角。切土・盛土は追加ゼロ。仮基礎支持高さは旧案に同じで、四隅地表の南北差は約25.2 mm。
- 旧39部材はBRep寸法・体積・全体重なり照合で全一致。供給屋根23部材＋旧配置仮設25部材を合わせ87立体。OCCTで想定3,741対のうちBBox 281対を体積検査し、意図しない交差0。FCStd/STEP再読込87立体、立体の境界対応確認。
- 模型の基準標高553.128 m、上階床556.428 m、棟頂559.936 m。雨仕舞い参考の軒最大幅3.180 m。6仮支持と上部19段目はCAD上で隙間なし。支持実力・建具・階段の接合・安全性は未検証。アクセス連絡線約76.88 m、最大上り18.48%は先行モデルのまま。道路の接地と材質について今回のGは変更しない。
- TerrainContextは旧推定Cの原ラスタから西櫓周辺を原三角形ピッチで切り出したもので、既存DEM・C地形を上書きしていない。門側と離れた局所図のため、完全な西木戸口模型は含めない。城内との接続や眺望は旧配置を保ち、この試験では方向の仮説確認に限る。史実と実地安全は証明しない。
- 追加の製品要求は現時点では出さない。壁第16便と内部昇降第17便は正式供給の成立後に照合。次はアクセス階段の地表・支承形状を受入用途ごとに分離して照合する。

## 再生成 Work Cloud
FreeCAD 1.0／OCCT 7.8.1、QGIS相当のGDAL Pythonデータ読み取り、Blender 4.3.2。
`make_trial.py` の第一引数は第15便の固定 `cad/stage4b/timber-roof-skin` ディレクトリ、第二引数は旧固定 `d1b4bd3187bbf219a02a44c1c88ae484a6b3d157` の `cad/stage4b/timber-roof-frame/roof-one.FCStd`（旧 #83 保全原本と同じSHA, 077c67e4…）。既存リポジトリのデータや出力フォルダを上書きしない。
```sh
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 research/issue82-wave15-fit/make_trial.py /fixed-castle/cad/stage4b/timber-roof-skin /fixed-roof-one.FCStd /tmp/new-west-tower
blender -b -t 2 --python-exit-code 2 --python research/issue82-wave15-fit/render_trial.py -- /tmp/new-west-tower
```
CADはローカル E,N,H（Hの基準548.66 m）右手Z上mm、GLBはY上m。GitHubに全編集原本を置き換えない。編集原本のFCStd、STEP、Blenderと配信用GLBは別保全ZIP、JSONは固定SHAと検査結果の公開用記録。
