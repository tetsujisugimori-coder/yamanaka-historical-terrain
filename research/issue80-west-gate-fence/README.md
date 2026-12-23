# 西木戸口・木柵と一体景観（隔離研究）

固定の[山中城 #79](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/79)のD3地形と進入路を保ち、正規に供給された[城郭3D部品の試用資産](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/69)を剛体配置する。本番表示、建設用途、実物通行、安全性、史実認定ではない。座標はEPSG:6676。地域平面は東・北・標高をmで記録、Blenderは東・北・上、配信GLBは東・上・南、編集CADはローカルmm。成形・縮尺変更なし。

採用は「柵C3」2区画、簡易木戸はD0（なし）。門への固定や連続した柵線は主張しない。木戸比較D1〜D4は造成D3とは別の符号で、非採用比較。D3地形・道・既存門・階段・平場は固定のまま。変更なしはGLBバイトと再配置ファイルで検証する。現地採用・史実・構造・施工・根入れ設計は未判定。

## 閲覧
オフライン配布ZIPを展開して Windows PowerShell から `py -3 -m http.server --bind 127.0.0.1 8774` を実行し、`http://127.0.0.1:8774/` を開く。道路、歩行目線、門前、城内、柵接地、断面を切替。地形のD3と木戸比較D3を区別。門の既存操作と、簡易木戸の固定姿勢を区別。

## ファイル
- `placements.json` 原寸変換・候補比較・供給および派生GLBのSHA-256。
- `place.py` `cadcheck.py` `editable.py`：固定入力に対する設計・編集・検証。
- `build-viewer.py` `package-variant.py` `exhibit.mjs`：従来のビューアーを別フォルダにコピーして本便の表示だけを追加。
- `browser.cjs`：PC／モバイルの表示・契約比較。外部通信なし。
- [史料台帳](research.md)・[先行依存・保全と正式CI](acceptance.md)・[計測工程](results.md)。

## 再生成（Work Cloud）
元ZIPは[固定保全票](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/79#issuecomment-7411350361)で特定し、承認済み保存先から読取。旧オフラインと旧編集原本を別個に展開する。詳細は配布原本の作業票を参照。再生成前に供給10原物のSHA-256を[公式一覧](https://github.com/tetsujisugimori-coder/castle-3d-parts/blob/347137de2a9c844e27c412d1476cb881a643a828/docs/stage4b/wave4-SHA256SUMS)と照合する。出所や単位を変えたり欠けた観測を補うように再生成しない。配信GLB・編集原本・比較画像・原ログの大容量物はGitに入れず、保全票で紐づける。
