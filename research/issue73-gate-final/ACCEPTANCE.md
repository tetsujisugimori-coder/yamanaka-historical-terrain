# A/F｜先行PRの固定版、審査と保全
2026-12-06 JST確認。main `b1891f33553f4c38815b3adb31984a8432831481`／tree `ece27faf32f981d481882b81b6c861b54a19c515`。全Draftが固定HEAD、技術受入は当該範囲に限る。公開用の本体や現況地形は変更なし。

|PR|固定HEAD|tree|直親または中間依存|既存の独立審査と留保|
|---|---|---|---|---|
|#74|1d03e0db3479427dd52c4ab27806a8d3c321c82f|571efcc5a66774dc0d6a264d1a5cbfa0449bdfb3|main|隔離比較PASS・現標高との適合FAIL、固定柵試験のみ|
|#76|02132743c5b6c44acfaee695b9ed22e1d3d47cee|4750e49020327a93414cc7ea21dd9daea5ecab6b|#74|C1局所幾何PASS・当該固定版の門道取り付きFAIL|
|#77|e4fd0f498c32d2f83df9b9834110fbc43f5f9846|681e0fe24dbaa50ad07586e20905d78a5f07124d|b34aafba→#76|階段比較PASS・当該版外側取り付きFAIL・初期俯瞰見切れP3|
|#78|efe236279044cca14be31116301c1746377a600e|7a88a9b6a6ef4aaa5240f16f32f5357a55a82d07|#77|R5幾何限定PASS・P3より外と旧全地表の連続検査は範囲外|
|#79|c1714057abe08b65be3368d29f73c797bc890e18|f30f864ccf3d04d5c772667112cf1606d278bfd2|#78|D3限定PASS・現地接道・放流・当時の地形はUNKNOWN|
|#81|877675c8ea71a7bdfad5c5ab04971b083fa571a5|70870a8037c4ff726f33c9674cf6ab52a456288c|8d303769→8df0e925→#79|C3一体景観限定PASS・比較補助環境パスP3|
|#83|4d0aedaa66f4052ee6a1598e28a1e34d83689fa3|144ec25dd21add6252e047af880859a34b4ae6bf|#81|西櫓P0/F4試験限定PASS・未供給の資格は新規確認|

## 既存保全票（同じ証拠を再生成・再保存しない）
|PR|既存照合|項目の実効範囲|運用保持下限 JST|
|---|---|---|---|
|[#74](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/74#pullrequestreview-6165254661)|3,364,263 B CRC91/SHA90、別配布5,380,116 B CRC68/SHA62|共有なし、全項目の実効範囲は未確認|2027-12-03|
|[#76](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/76#pullrequestreview-6168889673)|12,258,251 B CRC138/SHA134|実効範囲全件は未確認|2027-12-03|
|[#77](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/77#issuecomment-7385044356)|19,533,088 B CRC267/SHA216|項目別所有者限定確認済み|2027-12-04|
|[#78](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/78#issuecomment-7394921100)|17,590,436 B CRC150/SHA147|項目別実効ACL UNKNOWN|2027-12-04|
|[#79](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/79#issuecomment-7411350361)|52,734,464 B CRC186/SHA183|[後日所有者限定を確認](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/79#issuecomment-7415254107)|2027-12-04|
|[#81](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/81#issuecomment-7415654064)|61,136,041 B CRC288/SHA285|項目別所有者限定確認済み|2027-12-05|
|[#83](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/83#issuecomment-7426292721)|30,902,221 B CRC198/SHA198|項目別実効ACL UNKNOWN|2027-12-05|

ここで利用した#81オフライン・編集原本はそれぞれ25,690,431 B／19,287,859 B、固定票のSHA-256と今回の直接取得一致。既存保全票のサービス保持保証は全てUNKNOWNで、運用下限と別。今回の付加版と再接続後の再生成物は旧原物と区別する。既存の保全判定を引き上げない。

## F 判定と実行計画
正式CI全件 NOT_RUN、先行PRごとの最終限定受入HOLD、マージ推奨NO。統合案は既存の依存順を履歴として #74→#76→#77→#78→#79→#81 と保持し、最終差分を検証する固定の統合候補を一つだけ作る。西櫓は別対象 #83→#85。統合候補のCI通過を個別HEADに遡及しない。既存の地形・公開アプリ・FWの内容は研究フォルダから分離。Draft解除・実統合・公開の承認はなし。

[中央 v0.3.0](https://github.com/tetsujisugimori-coder/git-preservation-gate/blob/79740b1dfb3d9990094f6b847dcf619fc6edcb61/docs/v0.3.0/gates-and-audit.md)の開始条件は別個の実行契約。静的見込み14 workflow／27実行ジョブ（PagesはPRでbuildだけ）。ジョブ上限未指定にはGitHub既定360分があり、案件の時間・容量上限と取消条件の実効性は今回は確定前。本リポジトリの待機/実行なし。他リポジトリ同時費用を含む現況と案件別許可を未確認。公開標準ランナーと保存費を区別する。対象用のCAD・ブラウザー・負対照を旧CIが自動的にカバーするとはしない。既存単体・契約・ビルド・Chromiumと適用可能WebKit、保護範囲、原票取得/個人限定の保存と独立照合を必要条件とする。Safari実機、歴史・現地配備、構造安全は別軸。
