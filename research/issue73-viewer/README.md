# 山中城 #73｜西木戸口 すり合わせ工房

推定Cの既存GLB、第3便D2、第7便D4200、および第4〜6便の参考組立を、素材を縮尺変更せずに開く独立した研究用ビューアーです。既存アプリ / Pages / PR #68 とは別です。

## 開き方

準備済みのオフライン組を受け取った場合はフォルダーを展開し、同フォルダーで次を実行します（Windowsでは `python` または `py -3` も利用可）。

```sh
python3 -m http.server --bind 127.0.0.1 8766
```

同じPCのブラウザーで **http://127.0.0.1:8766/** を開きます。インターネット接続は不要です。HTMLのダブルクリックではローカル fetch / ES modules が動かないため、HTTP経由で開いてください。終了はサーバーの端末で Ctrl+C です。

1. 「模型」で「推定C」「D2」「D4200」を選び、「地形」で現況A／推定C／なしを切り替えます。同一視点を選び直すと画角を揃えて比較できます。
2. 「門扉」で閉鎖、左右片開、両開、中間姿勢を選べます。推定Cだけは既存GLBの固定姿勢（扉は概ね ±11.5°）です。中間と非対称は閉鎖のGLBを軸周りに剛体回転した表示です。
3. 「部材」で単独を表示。D4200の柵は、50 mmの隙間（CAD X=±4.775 m：基礎との境界接触2組）と、300 mmの隙間（CAD X=±5.025 m：部材の接触なし）の2案を切り替えます。隙間は柱との水平距離で、地面との離隔・接続ではありません。第4便・第5便・第6便は独立した参考組立で、地表や西木戸口への接続を主張しません。
4. 黄の接続点は工房ポート位置の一致のみ。赤は解析で得た部材下面が地表より低い位置です。赤が見えないことだけで非干渉と判断できません。埋設を想定する基礎と扉板の負の値を同じ意味で扱いません。

## ソースから再現

Node 22以上・Python 3・Git。Yamanakaチェックアウトで固定依存を `npm ci` で準備します。Castleチェックアウトには公開固定版 `0779dbe3e3658d9c6899c43957f01ef4f8a538f8` と旧D2の公開固定版 `c2f2ed8f5170d372208d739276eb0bca4d5c110a` の両方のGitオブジェクトが必要です。山中城の固定版は `b1891f33553f4c38815b3adb31984a8432831481` です。必要な場合は対象SHAを各 `origin` から取得してください。ファイルはGitオブジェクトから読み出すため既存checkoutの変更は不要です。

```sh
node research/issue73-viewer/prepare.mjs /path/to/yamanaka-historical-terrain /path/to/castle-3d-parts /path/to/new-preview /path/to/comparison-summary-v2.json
cd /path/to/new-preview
python3 -m http.server --bind 127.0.0.1 8766
```

最後の解析JSONは任意。省略時は解析点・離隔に「未収録」と出し、表示はできますが、同梱するブラウザー試験の測定値照合は成立しません。JSONの対象treeを準備時に照合します。出力には17〜19 MB程度の固定GLBとライブラリー等が入ります。リポジトリに再登録しないでください。既存ファイルは同じバイトなら再利用し、異なる内容は上書きせず停止します。

```sh
node research/issue73-viewer/test-browser.mjs http://127.0.0.1:8766 /path/to/new-evidence /path/to/yamanaka-historical-terrain chromium webkit
```

GPUが制約されたLinuxでは、PlaywrightのChromium headless shell＋SwiftShader、WebKit WPE＋Mesaソフトウェア描画を使います。実行ファイルを固定する必要がある場合は `Y73_CHROME` または `Y73_WEBKIT` を使用します。証拠ディレクトリは試行ごとに新規としてください。

## 根拠と限界

- 3D姿勢は固定GLBと上流の工房v2ロード・造形境界チェックを再利用。第5便は上流固定原GLBと上流の剛体姿勢生成器から生成した派生物で、原GLBのハッシュとは別です。生成資産ハッシュ台帳は `config.json`。
- 座標系はEPSG:6676の局所、glTF東/上/南。原点を描画用に門付近へ移し、CAD換算は `E=y−191.2, H=z+548.660, S=x+35`（CADのmmは事前にm換算）。高さ・寸法に倍率を掛けていません。現況Aは配信用5 m、推定Cは既存パッチ合成の表示面です。DEM1Aそのものとは別です。
- 観測は離散姿勢・既存面だけ。史実・歴史地表・実施工・荷重、戸当たり等の直接接続、現位置への試験配置、正式採用・公開は保証しません。
- 元の研究結果は [山中城 #67](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/67)、[山中城 #70](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/70)、[城郭パーツ #70](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/70) を参照。三島市への照会は実施していません。
