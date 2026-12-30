# 山中城・城域一望R6（隔離検証） / AW〜BK

2026-12-10 JST。現況Aの観察・架橋仮説・造成比較を分離した研究候補。公開版ではない。旧 #92/#95、既定のPages、正式採用品を変更しない。

## 固定と再現
- Git正本の基点は main `b1891f33553f4c38815b3adb31984a8432831481` / `ece27faf32f981d481882b81b6c861b54a19c515`。R5の隔離HEAD `58cee7e7a420eb10345a50a39c4eb3a6be4050cf` / tree `5dc1f789cadcdf572428eba8aa8017e09bc5f500` はGitHubからref取得不可。R5本人用ZIP（28,244,226 B、SHA-256 `64d77bfd25d8dcffa4f797cd36edd22c2cd9c443bad5db22d141cd69d3be9d46`）の内部固定票と目録54/54を照合して継承した。Gitの親子関係とは区別する。R5由来GLBは10件全バイト保持。
- 空の展開先で本人用R5 ZIPを検証して展開し、ここの `index.html`, `r4.css`, `notes.js`, `layers.json`, `bridge-r6.json`, `west-comparison.json`, `features-r6.json` をコピー。パッケージにしかない大容量派生GLBは下記から再生成する。Node と Three.js 0.180.0、esbuild 0.25 系で `esbuild scene.js --bundle --minify --outfile=展開先/viewer/viewer.js`。配布済みpackageにはバンドルとライセンスが同梱され、Nodeは不要。
- `build-features-r6.py production/gis/castle-dem-1m.tif OUT` をGDAL + NumPyのあるPythonで実行、出力GLBをviewer/assetsへ。現況地名の案内点・比較関係は[三島市の案内図](https://www.city.mishima.shizuoka.jp/uploaded/attachment/1069.pdf#page=5)と現地案内の公開位置（© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)）との照合。観察窓の縁は遺構・史跡の外縁ではない。詳細は [BA-BB.md](BA-BB.md)。
- `build-bridge-r6.py R5/viewer/assets/honmaru-A.glb OUT`。既存1 m GLBの実三角形でA/B/Cを計算。[AY-AZ-bridge.md](AY-AZ-bridge.md)を参照。比較時だけ描画し、デッキ下の空隙や通行上の不連続を隠さない。
- [WEST-BC-BD-BE.md](WEST-BC-BD-BE.md)の二つの固定R5 GLBと#86由来排水記録で9 GLBを別出力。R5や供給元を上書きしない。W20は数値照合のみで未供給GLBは配布しない。
- ローカル `START-R6.cmd` は別展開先で実行。Python 3、WebGL2のあるEdge/Chrome。起動範囲はループバックのみ（iPhoneから直接開けない）。携帯幅の試験はiPhone実機ではない。実機確認する場合は、専用展開先で起動し、全景→岱崎→架橋A/B/C→造成→全景、回転・拡大縮小、解説、Ctrl+C停止を確認。PC／携帯用正規の隔離HTTPS配信はこの便で設けていない。

## 受入境界と優先再開
- AW：R5 ZIP、目録、#92/#95固定の照合。#92旧正式FAILはそのまま。旧原ログは回収済みで、欠落としない。
- AX：本丸西橋、二ノ丸橋、本丸北堀を区別。犬走り0.30–0.60 mは木橋寸法ではない。1989年報告の原図・近代橋計画の基準点、岸線・支点の精密比定待ち。
- AY/AZ：比較CAD相当の3D案3本と木橋要件。高さ・現地支持は成立しないので全案未採用。
- BA/BB：現況詳細6区域と広域1窓。北条丸を二ノ丸から重複分離しない。南櫓・ラオシバなどは範囲未照合。関係線8本は現況地表プロキシの長さ・勾配であり道筋・歩行経路・造成量ではない。
- BC/BD：地形接合と意図的な造成を分離。B1の幾何接地と地質／支持力・降雨時の排水能力を分離。現実の施工案に採用しない。
- BE：W20は既存参考姿勢における浮き／貫入の数値照合、正式供給HOLD。展示の外壁・門扉・脱落防止は既存の正式採用範囲のまま。
- BF/BI：既定の現況A、参考C、比較と関連資料。史料本文はAtlas #82、出典の古図・発掘・現代整備の区別を維持。合戦進行とコミュニティは未実装。
- BG/BH：初期の西側大型GLBの読み込みを非同期化し、城域には4 m抜粋を採用。詳細はオンデマンド。ソフトウェア描画の計測はGPU実機ではない。
- BJ/BK：参照先は #89/#94。正式CIは独立したソース契約で、本人用のZIP全体や足元を検証したとはしない。固定PR・実機・原物の長期保管は個別に判定。中央規約v0.4.0を本案件に自動適用しない。

Work Cloud: 統括による隔離ブラウザー統合・固定・提出、別担当による史料、DEM、架橋、BC〜BE、独立試験。Work Local（ギャラリア）: 別担当が書込不可の接続と予算・ストレージ・実機前提を確認。Python／GDAL／NumPy／Node／Three.js／Playwrightを使用。原図PDF/画像・未供給GLB・非公開保全先識別子はGitへ含めない。
