# 山中城 #73｜固定供給台帳と周辺部品の取合い

対象：[山中城 Issue #73](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/73)。既存の地形と模型は変更していない。CAD・STEPはZ上mm、工房配置は右手Z上m、GLBは右手Y上m（`(X,Z,-Y)`）。ここでいう適合は下表の明示された試験条件内だけ。歴史的な位置・様式・寸法、現場施工、連続動作、安全性を認定しない。

## A｜固定供給

山中城 main `b1891f33553f4c38815b3adb31984a8432831481` / tree `ece27faf32f981d481882b81b6c861b54a19c515`、城郭パーツ main `0779dbe3e3658d9c6899c43957f01ef4f8a538f8` / tree `45d00cf2e1d1e4bc2455baa90b2775b672bd9092` を公開Gitから取得し、両方の AGENTS.md を確認。山中城 Draft #68 の固定版 `a9530c06` は既存の地形解析方法参照専用。HOLD解除なし。

| 便・需要 | 公開固定版（受入HEADとのtree一致） | 部品・組立と状態 |
|---|---|---|
| 1 / YAM-001〜003 | [eaabc5f / #53](https://github.com/tetsujisugimori-coder/castle-3d-parts/tree/eaabc5fe0a2514c4fad7cdf7a51f862c1134c5bb) | D0板270×130×2850 mm×6、桟1850×170×150 mm×2（2型式・8配置）。D0の輪郭試験は[山中城 #66](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/66)で公開済み、常設復元ではない。 |
| 2 / YAM-004,005 | [8f07c93 / #56](https://github.com/tetsujisugimori-coder/castle-3d-parts/tree/8f07c93ce0ed9a68dcae03d0debb5fd21ba43e6d) | D1、左右板・桟を共有。柱300 mm角×3000 mm、軸受Ø54内径／ピンØ50、5型式・26配置・8接続。柱芯4600、軸芯4000 mm。 |
| 3 / YAM-004,005 | [c2f2ed8 / #59](https://github.com/tetsujisugimori-coder/castle-3d-parts/tree/c2f2ed8f5170d372208d739276eb0bca4d5c110a) | D2、8型式・31配置・14接続。柱脚460×460×150、仮基礎720×720×200、梁5500×390×390 mm。柱脚上面Z=0、基礎下面Z=−350 mm。[#67供給](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/67)、現位置HOLD。 |
| 4 / YAM-006,007 | [347137d / #62](https://github.com/tetsujisugimori-coder/castle-3d-parts/tree/347137de2a9c844e27c412d1476cb881a643a828) | 木柵PAL-U01 B0左右×2＋簡易木戸GATE-SIMPLE-01 B0×1・2ポート接続。B1/B2は木戸の45/90°固定姿勢。山中城[#69](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/69)の参考供給。 |
| 5 / YAM-008 | [25468a5 / #65](https://github.com/tetsujisugimori-coder/castle-3d-parts/tree/25468a570f24f2bc0f11119332524d31e22f068c) | 両柵を維持しGATE-LOCK-01姿勢を置換。閉鎖解除・70 mm挿入・140 mm固定・解除90°。山中城[#71](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/71)の試験供給。西木戸口の大門とは別。 |
| 6 / YAM-009 | [5dc3046 / #68](https://github.com/tetsujisugimori-coder/castle-3d-parts/tree/5dc3046bc6f7ca7375a4482c98ed7164f8c37ee9) | 2400×2400 mm・床上3300 mm、D1柱を再利用、4柱＋2梁＋3根太＋8床板。工房1配置・17部材、ポート0。西櫓候補として位置未定。本件では単体、正式採用なし。 |
| 7 / YAM-004,005派生 | [0779dbe / #70](https://github.com/tetsujisugimori-coder/castle-3d-parts/tree/0779dbe3e3658d9c6899c43957f01ef4f8a538f8) | D4200、使用9型式（カタログ10定義）・31配置・14接続。柱芯4200、軸芯3600 mm。内端板70 mm・横桟1650 mm・横架材5100 mmの派生。閉鎖時桟40 mm・板端170 mmの設計隙間。 [正式供給票](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/67#issuecomment-7363892816)、配置未承認。 |

`inventory.py` は固定Gitオブジェクトからカタログ、正本参照、各BOM、ポートの方向、パーツ境界、既知ハッシュと実バイトを集計。既知ハッシュ照合は19+19+19+33+23+4+20＝137行（再利用資産の重複出現を含む）。第6便のマニフェスト自体も採寸外の取得指紋として記録した。7便とも公開マージとその受入HEADが同tree。第7便の受入HEADは `5e779e860d56ce369f2e82c91719e06366d4cb65`。資料は上流設計・供給記録と既存Cを分離し、部品の歴史的根拠として同一視しない。

## D｜周辺部品を実CAD・地形で比較

| 相手・条件 | 状態 | 観測・留保 |
|---|---|---|
| 第4便 PAL-U01 ⇄ 閉鎖・45°・90°の簡易木戸 | 適合（上流設計の固定姿勢） | ポート `upper-rail-end-v1`、柵X=±2.475 m、木戸X=±1.050 m、Y=−0.1245、Z=1.4666667 m。柵中心±3.525 mで対向・一致。CAD再読込で3姿勢各210組・1延長378組を追試、負対照4件。試作の仕口や土塁位置は未検証。 |
| 第4便 PAL-U01 ⇄ D2/D4200門柱 | **不適合（直接接続）／要設計** | D2/D4200の柱ポートは軸受・上下支持専用で上横材端ポートがない。無縮尺の左右併置を、門柱外面から−1/0/+50/+300 mmの4条件で実CAD比較。+50 mm時の柵中心XはD2 ±4.975 m、D4200 ±4.775 m、Y=0.2、Z=0。両型とも固定柱・脚・基礎・梁との体積交差0だが脚境界に2接触、固定不能。0 mmで体積交差0・8接触。1 mm内側の故障対照で両型それぞれ6体積交差（柱1件あたり330000 mm³、各横桟6300 mm³）。+300 mmは固定構造への接触0で隣接するだけ。動く葉との全姿勢の新規干渉試験ではない。 |
| 同+50 mm試験候補 ⇄ 既存地形 | **不適合（同一支持高のまま）** | 門座548.659973 mに固定した柵底の三角形投影。D4200推定Cで左−92.3〜−22.4 mm（埋まり）、右+22.3〜+92.2 mm（浮き）。現況Aの配信用面では左+3.690〜4.423 m、右+3.254〜3.415 m。D2推定Cは左−94.7〜−24.8 mm、右+24.7〜+94.6 mm、現況Aは左+3.712〜4.452 m、右+3.265〜3.417 m。符号は底面−地表。土塁・通路を含む現地ルートと当時の柵位置はUNKNOWN。柵に合わせて地形を加工しない。 |
| 第5便 閂・案内・受け・戸当たり ⇄ 第4便簡易木戸 | 適合（専用組立の4固定姿勢） | FreeCAD/STEPで木戸23＋柵7ソリッド、4×703=2812組と負対照8件を追試。閉鎖B0からのみ取込む。現物耐力・連続動作は対象外。 |
| 第5便 ⇄ D2/D4200大門 | **不適合（そのまま移植）／要設計** | 元の単葉木戸は外幅2100 mm、開口1200 mm、軸(-540,0,100) mm。大門は双葉、軸（±2000/±1800,200）mm、上下支持高さ400/2100 mm。元閂900×20×40 mm・+Xに最大140 mm、閉鎖の受け端X600〜680 mm（元モデル中心合わせの場合、大門右柱内面X2150/1950 mmまで受け最大端から1470/1270 mm）。大門の中央二枚を閉じる機能に受けを置き換えるなら取付板厚・位置・荷重と可動検証をやり直す必要がある。素材の再利用可能性は未検証。 |
| 第6便 一間架構 ⇄ 西櫓・見張台の候補 | 適合（独立参考モデル）／未検証（設置） | 固定FCStd/STEPで17部材一意照合。固定.blend/GLBとも17メッシュ・204三角形、実寸一致。4柱芯は2100×2100 mm。大門へ接続するポートはない。西櫓の形・寸法・位置はUNKNOWN。屋根・梯子・床下基礎・実物強度・見張り性能はNOT_TESTED。 |

地形投影は既存の山中城PR #68 の配信用GLB三角形抽出・クリップを再利用。現況Aと推定Cを切替え、一方を他方の高さの証明に用いない。座標は `(E,N,H)=(-191.2+Y,-35-X,548.6599731445312+Z)`。柵の候補は外観を比較するためだけで、指定された水平距離は省略しない。

## F｜修正要求と担当

| 優先 | 分類 | 対応先・次試験 |
|---|---|---|
| P1 | 5 地形研究 | [山中城WTR #70](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/70)で支持高さと独立した通路断面を追う。設計地形を扉に合わせて変えない。1972年1:100図葉・1974/75施工断面は未取得。三島市文化財課：[刊行物・窓口](https://www.city.mishima.shizuoka.jp/page/1303.html)、055-983-2672。問い合わせ・訪問なし。 |
| P1 | 1 配置 | 山中城 #73。柵の直結を保留し、別支持で近接させる試案から。地表差に合わせる場合は左右柵を個別比較し、横材を通行域へ突き出させない。見栄えの修正だけで取合い合格としない。 |
| P2 | 2/4 接続定義・新規部品候補 | [城郭パーツの需要 #47](https://github.com/tetsujisugimori-coder/castle-3d-parts/issues/47)。連続柵が必要な場合のみ、今回の比較配置で柱外面⇄柵端50 mmの離れを候補に、柵側ポート（Y=−124.5 mm／Z=1466.667 mm、±X、固定3D形状）を残し、大門柱側に独立した受け位置・接合方式を設計する。50 mmは試験ギャップで制作寸法ではない。地盤補正・通行包絡は事前条件。 |
| P2 | 3/4 部品改訂・新規部品候補 | 大門用固定具が必要かを先に決める。必要なら大門閉鎖時の40 mm横桟隙間・170 mm板端隙間、取付板面と回転軸の実測からピン位置・閂案内・受け・戸当たりの別組立を設計。第5便の正本を改訂せず、元組立の運動記録をそのまま大門に転用しない。 |
| P3 | 6 史料・演出 | 歴史体験webには、門・単葉木戸／柵・一間架構の別系統、現況Aと推定Cの切替、視点から確認できる姿とHOLD事項を共有する。史実不明を演出表示で補う場合は表示区分を明示。西櫓への架構配置や現地施錠はこの工程に含めない。 |

## 再現（読取・別出力）

Debian 13.7、FreeCAD 1.0.0 / OCCT、Blender 4.3.2、Node、Python/NumPy。カタログに示したCAD・配布資産は再コピー不要。固定commitを持つ城郭パーツの公開チェックアウト `CASTLE`、山中城基準の公開チェックアウト `YAM`（固定Draft #68のGitオブジェクトも必要）から、別作業領域で以下を実行した。第4・5便は上流の試験器を再利用し、比較配置は独立した算出スクリプトで評価した。本書作成ではCI起動・GitHub投稿・独立最終審査を行っていない。

```sh
python inventory.py "$CASTLE" "$YAM" > fixed-inventory.json
QT_QPA_PLATFORM=offscreen PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 peripheral.py "$CASTLE" > peripheral.json
python fence-ground.py "$CASTLE" "$YAM" > fence-ground.json
blender -b -t 2 --python-exit-code 1 --python bay-mesh.py -- "$CASTLE/cad/stage4b/timber-bay"
```
