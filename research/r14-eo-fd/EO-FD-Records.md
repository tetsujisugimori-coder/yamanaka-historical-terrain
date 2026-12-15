# R14 EO・EP・FD：独立取得／受付条件の照合

実施：八兵衛から委任された records 担当、2026-12-15 12:22:36 JST、Dot Cloudの別作業域。GitHub連携とLibraryの正規取得、Python 3.13.5、GDAL 3.10.3、Git 2.56.1。実機・独立資格情報・障害領域の分離は未検証。

- 承認：[山中城 #94](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/94#issuecomment-7720163057)および[WebKit #28](https://github.com/tetsujisugimori-coder/webkit-compatibility-lab/issues/28#issuecomment-7720162213)を正式コメントで読み戻し。R13は「開くが操作できない」、具体的操作・環境・JS実行は未特定。WebKit原因の断定不可。
- R13 HEAD e601a333814e11a299443a523d1098b11b201afc、tree 0ff87816ad85157c53d3c7459773d2426c4ae22a（固定通知・ZIP固定票一致）。R12 HEAD 376b2560a5f5f34bcc7c7442628d06f5635bef8c、tree 384532b22207adbe691eff00f0cfa73bde011071。
- Libraryから両ZIPを直接取得。R12 43,883,476 B、SHA256 6522541ad386f0f1b65fbe5d57c0135a2901f2ab49404cdd77f8c4bf11313c41、CRC 654/654。R13 45,631,835 B、SHA256 81e763e56ffd1897e152983461354324ebfe49cc2b2a4eb886a91fbc6f97cfba、CRC 682/682。R13のR12/と単体R12の全654メンバーは名前集合と全バイト一致。Library配布同一性の証拠であり正式保全ではない。
- R13固定スクリプトを固定DEM（EPSG:6676、SHA256 4da1dea8ef87e7bb0dbeb3a0edbf9959f2e93b5753343bb9224eee44bd10c850）で別作業域再実行。CSV/JSON/実OBJ4件、6/6が配布原本と全バイト一致。スクリプト内の路面形状検査も実行。E4終端地表最大差70.08411 mm、E3 239.92955 mm、E2 246.03258 mm、E4最大横断28.30757%。E4の同一案内での時系列改善値ではない。再生成物は比較対象で、配布原本・旧失敗の代替ではない。
- 現行mainは b1891f33553f4c38815b3adb31984a8432831481 / tree ece27faf32f981d481882b81b6c861b54a19c515。固定版の17 workflow定義中14件は無条件 pull_request、残り3件はパス指定。Draftをmain宛てに開くと起動対象。新規 research/ ブランチは既存全pushブランチフィルタ（main、feat/**、個別feat）対象外。
- 現行中央判定はv0.5.0と GPG-CI-LOG-ACQUISITION v1.0.0（2026-12-14 18:48:14 JST発効、[中央 #31記録](https://github.com/tetsujisugimori-coder/git-preservation-gate/issues/31#issuecomment-7694393479)）。公式一括 原ログZIP、Artifact原ZIP、Jobログ本文を分離。案件の分類・認定先・保持・実効権限・容量・予算・独立直接再取得の条件なしに正式CIまたは正式保全をPASSにしない。本担当は両操作を実行していない。
- 共同研究の既存窓口：歴史体験web PR #23、城郭パーツ #102（橋の接合）／#93（西櫓）、WebKit Lab #28、中央 #17（CAD・履歴複合の原証拠引継ぎ）。本担当は読取りのみ。
