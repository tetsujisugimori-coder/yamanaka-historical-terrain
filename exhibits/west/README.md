# 西木戸口・西櫓の参考展示（西部第1版）

公開候補の入口は `index.html` の「西木戸口と西櫓の参考模型を見る」。既存の1590年景観、`public/`、`production/`、現況DEM、既存保全検査は変更しない。新しい展示は比較実験を含めない静的な別ページである。

## 範囲と固定原本

- 基準main `b1891f33553f4c38815b3adb31984a8432831481`／tree `ece27faf32f981d481882b81b6c861b54a19c515`。
- 共有研究依存：#74 → #76 → #77 → #78 → #79 → #81。ここから西木戸口 #86 → #87 → #91、西櫓 #83 → #85 → #88 → #90。13 Draftの変更174パスは research/ 以下で個別差分に同名なし。旧Draftや原証拠は統合・書換え・閉鎖しない。
- 西木戸口 [#91](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/91)：元の固定ビューアーから D4200閉鎖、D3、C3の木柵14メッシュ、B石10メッシュの可視形状のみを選択。C1・B1・R5を差し替えず、D3固定地表に含む。比較用の仮石、注記線、見かけの流下線を除く。展示は固定姿勢と観察地点の切替。扉の開閉性能そのものは展示しない。
- 西櫓 [#90](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/90)：既存BのGLBを無変更で再利用（地表込み70メッシュ）。正式供給は第15便の屋根まで。外部階段Aは旧Draftに保存し、外壁・窓・建具・梯子・床開口は未供給。
- 水理・侵食・実放流先・現地支持安全・史実確定を主張しない。軸受は設計候補のみで未供給。位置基準の異なる2モデルを、このページで一つの連続メッシュとして重ねていない。

## データ検証・公開方法

- `assets.json` は元の審査HEAD/tree、展示GLBのサイズ・SHA-256・メッシュ数・観察地点を保持。ビルド時に圧縮原本および展開GLBを両方検査し、実行時にも読み込んだGLBの全バイトを照合する。欠落・破損・WebGL不可は画像へ切り替え。GSI加工を明記。
- Gateは固定配布バンドル（SHA-256 3451a247a7d0cab58f77aae3b619bbf48d945548a68290b7e6ac5b5f8934d0fe）を承認済み保全から開き、研究viewerのD3/D4200/閉鎖/C3/Bを表示。軸・説明ガイドを表示対象外として `surfaces` と `shapes` の可視ノードをThree GLTFExporter 0.180.0で出力。木柵14、部分石張り10、全59メッシュを照合。Towerは#90の `tower-mode-B.glb` そのまま。gzip -n -6で原本を梱包、元GLBは展開で復元する。編集正本と元比較ZIPは別保全し二重登録しない。
- `npm test`、`node scripts/stage3b5-preservation.mjs`、`GITHUB_PAGES=1 npm run build`、次に `node exhibits/west/browser-check.cjs`。最後はPlaywrightブラウザーの事前導入が必要。接続先はループバックのみ。実機Safariは未試験。
- Pages候補の既存ワークフローを変更していない。候補PRで実際に動いたチェックアウトのtreeを照合し、公開後は配信版のビルドSHA、トップからのナビゲーション、GLBハッシュ、両場面を再確認する。PRのPagesジョブは公開をしない。正式CI・独立審査・保全の未達はHOLD。

工程の実行環境：Work Cloud（Node、Vite、Three.js、Chromium、WPE WebKit）。元CADはWork CloudのFreeCAD／Blender。GitHub設定・旧Run原ログの読取確認はWork Local・ギャラリア。

独立再抽出で、初稿に残っていた比較専用1メッシュおよび石の法線欠落を検出した。配布ZIPを独立再取得して抽出し直した。石10個の頂点・索引のバイトは旧候補と一致し、法線は固定配布ZIPの内容を採用。試験結果は新候補に対して更新する。
