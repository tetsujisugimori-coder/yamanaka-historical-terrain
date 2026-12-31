# 山中城 R8｜城域一望・研究確認版
R4–R7に上書きせず別フォルダーへ展開。Windows で Python 3.10 以降 + Edge/Chrome、`START-R8.cmd`。初期表示は現況。「参考景観」を入れると展示仮説の建物・暮らしが見える。閲覧後は黒いウィンドウ上で Ctrl+C。インターネットなしでも模型を閲覧可能。史料リンクは外部サイト。
- 比較図面は現地施工用ではない。歴史的支点、地盤耐力、降雨時性能、実荷重・動的性能を保証しない。
- 固定版・保護GLBは FIXED-VERSION.json。SHA256SUMS はパッケージ内実バイト照合。
- 再生成: Python 3.10+、Node と Three 0.180.0 / esbuild 0.25.12。ピン留めしたR7原ZIPを入力に `python pack-r8.py R7.zip R8.zip --node-modules <dir> --head <R8 Git HEAD> --tree <R8 Git tree>`。既存出力には上書きしない。同一 zlib／依存版での再生成を対象とする。
- WindowsとiPhone実機とは別にデスクトップブラウザー試験を記録する。iPhoneの表示確認は IPHONE-TEST.md。
