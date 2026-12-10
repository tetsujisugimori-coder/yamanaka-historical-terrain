# R8 CB–CQ｜工程・作業ログ・再開点
プロトタイプは研究用。歴史確定・地盤支持・正式受入・採用・公開は別判定。

|工程|今回の対象|作業環境・担当／ツール|判定（試作の範囲）|
|---|---|---|---|
|CB|R7 ref・tree・配布・独立記録、R6のソースCIと通常回帰の区別、旧指摘再現|Work Cloud・統合担当＋独立担当／git, GitHub, zipfile, Chromium Three.js|PARTIAL（旧正式外観性能と長期保全は開いたまま）|
|CC|15施設ID継承、5棟の高さ基準、表示GLBと142/172部材CAD別管理|Work Cloud・統合／Node, git, SHA-256|試作PASS／CAD未導入|
|CD|標準観察ボタン・施設・台帳の同期、図面往復・復帰、未比定・異常|Work Cloud・表示実装／Three.js, Chromium, WPE|試作PASS|
|CE|本丸の詰所・炊事小屋、二ノ丸の蔵・作業小屋、元西櫓の見張り小屋。柵・接続の表示|Work Cloud・表示実装／編集可能JS形状, WebGL|参考制作PASS／史実・現地採用HOLD|
|CF|7区域×6条件、20×20点・6支点、土量と位置・向きの比較|Work Cloud・土木担当／Python, NumPy, 固定GLB|比較PASS／支持・造成採用HOLD|
|CG|通路A〜D、B1の6案、平面・縦断・横断・編集可能3D比較|Work Cloud・土木担当／SVG・JS、GLB参照|PARTIAL、模式地盤・支持の成立未確認|
|CH|木橋の3案、R6断面上で橋端を調整。全案途中で干渉|Work Cloud・史料＋土木担当／原資料公開ページ・DEM派生断面・SVG・JS|PARTIAL／取り付けFAIL／原図・支点HOLD|
|CI|部分石張りBを維持、排水折線6本・処理7案、局所勾配の定義|Work Cloud・土木担当／Python・地形折線、SVG・JS|PARTIAL、水理・流末の有効性未確認|
|CJ|共通3D形状由来の5棟×8実投影・断面、SVG、PDF生成|Work Cloud・図面担当／Node, Inkscape, pypdf|試作PASS（既存西側は旧図票・供給元図面を別扱い）|
|CK|仕上・建具・部材・数量・建築概要。材料候補・UNKNOWN|Work Cloud・図面担当／Node, CSV, JSON|試作PASS（模型数量）／現地の材料規格未確定|
|CL|既存56記録を継承、土木施設・通路・断面・比較土工CSV|Work Cloud・土木担当／NumPy, SVG・CSV|試作PASS／実施工土量UNKNOWN|
|CM|本丸・二ノ丸で既存軽量品を床上に隔離仮置き。模型の足元と通路の外接箱を照合|Work Cloud・表示実装／Three.js Box3・GLB|限定PASS／現地配置・供給HOLD|
|CN|城域一望、参考景観は既定OFF。旧GLB保護と比較の選択|Work Cloud・表示＋統合／Three.js, esbuild, zipfile|試作PASS|
|CO|城郭体験・建築・土木・史料の導線、共通ID、拡張非必須を分離|Work Cloud・表示＋図面＋土木／HTML・JS|試作PASS|
|CP|ソフトウェア描画ベンチと既存試験。Windows/iPhoneと正式CIは別|Work Cloud・統合／Chromium, WPE, Node、ギャラリア・別担当／接続とランチャー条件確認|PARTIAL。実機の完了状況と最新CIはIssue #94|
|CQ|独立審査と別コピー照合、研究差分専用のDraft|Work Cloud・独立担当＋統合／GitHub, Library, CRC/SHA, ブラウザー|保全長期HOLD。監査結果はDraftとIssue #94に追記|

## CBの指摘の受け口
- P2-01：R7旧寸法からの継承ではなく形状と登録を同じ定義から生成する。P2-02：R7の西櫓表示を別供給元のCADと混同しない。P2-03：観察地点・資料選択・深いURLを同じIDで解決する。
- P2-04：入力R7 ZIP固定＋依存版固定＋再生成スクリプト。旧ZIPをさかのぼって変更しない。
- P2-05：R6正式外観性能は失敗・試験本体なし。R8隔離結果を正式試験に読み替えない。
- P2-06：配布再取得と正式保全を区別する。保存先認定・実効権限・保持・復元条件を経てから別途再開。

## 再開手順
1. R7の既存配布ZIPとR8のHEAD/treeを照合する。R8はR7のDraftを基点にした積み上げ差分。R7の受入前にmainへまとめて入れない。
2. 史料の未確定部は比較仮説のまま保つ。次の有効な現地作業は本丸西堀の支点・測量基準を原図で照合。B1は上下の支持面と横拘束を設計案ごとに固定し、模式地盤から現況断面へ移す。
3. 正式CI起動はプラン上限・ストレージ・原証拠保存経路確認後。導入工程を分けて取得／依存／起動を記録するが、旧FAILや既存受入条件を緩和しない。
4. 実機試験票を回収し、別端末・別ブラウザーから取得と復元を確認する。オフラインは欠損と断定しない。
