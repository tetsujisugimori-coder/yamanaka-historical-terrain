# R8 建築図面・帳票（CJ / CK）
西木戸口・西櫓は既存R7施設図票または供給元の固定版図面を参照。ここでは西櫓（142/172部材）のCAD版の混同を避けるため、新規の本丸・二ノ丸・元西櫓サイト向け展示仮説5棟だけを対象とした。模型の設計根拠や地盤・荷重は保証しない。

- viewer/architecture.mjs が編集可能な形状ソース。X 東 / Y 上 / Z 南、単位 m、各建物のベースを Y=0。FreeCAD等の建築CADではない。
- node research/r8-study/engineering/draw.mjs で SVG 40枚、CSV 5種と drawings.json を再生成。Node 外部パッケージ不要。出力先を引数で指定可。
- SVGは編集可能な閲覧原本。幾何は 1 m = 10 mm、A4横、原寸1:100。幅/奥行は床の外形、屋根外形は水平上下限。基壇・床・軒・棟はすべて模型基準。平面は床上1m、東西断面はZ=0、南北断面はX=0。中心断面は形状の交線のみで、背後の形状や仕口は描かない。
- 面材の材積はUNKNOWN。箱形合計から重複・仕口を控除していない。屋根装飾線を材料量に足さない。CSVは UTF-8 BOM 付き。材料・樹種・建具・金物は未確定。
- 検算: node --test research/r8-study/engineering/test.mjs
- 供給元の西櫓 CAD 図面参照（未マージ）: https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/105
