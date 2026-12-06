# 山中城・西櫓 B案：下階入口の手前まで

対象：山中城 #82、先行 Draft #88（`53cc3c7107e24f99dbdb76762635b773db7988ae` / tree `471c84a37b71ca6f178626961bdca0490779564d`、親 #85 の `de97ab4ad99ffda44a3303438a26b65980611ccf`）。この先行原本の編集ZIPを読み戻し、CADとシーンのSHA-256を固定した。D3の連絡路・地形、既存の103立体と外階段、山中城本体、門扉軸受は変更していない。

- **E（既存組立PASS／新供給WAITING_SUPPLY）**：[第15便の正式供給](https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7438785238)を維持。第16便 [#92](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/92) と第17便 [#94](https://github.com/tetsujisugimori-coder/castle-3d-parts/pull/94) は作業開始時点でDraft。外壁・妻壁・窓・建具、床開口・梯子は未組込み。第16便の `S_1_L1` 開口840×1900 mmは位置予約の参照だけで、部品ではない。W16/W17を正式供給扱いしない。
- **G（下階候補までの幾何PASS／排水・地耐力UNKNOWN）**：固定P0/F4座標でN−0.35 mの旧外階段起点から土道を延長し、敷居候補 N5.860 m・E−131.000 m・Z553.128401 mまで6.21 m、D3接続から全体83.088 m。路面幅1.2 mの可視化は既存地表頂点色のみ。地表は敷居より58.06 mm低く、幅0.80 m・長さ0.75 mの石1点で接続。石下面は固定地表へ12 mm重ね、浮き無し。CAD上の占有0.600 m²、約0.02462 m³、地形面の変更0 m²・切盛土0 m³。実際の施工で必要となる掘り据え、耐力、降雨流下、石の滑りは未知。縦断・横断の表示は固定TINとCAD定義から作図し鉛直方向を強調。
- **H（同一視点比較PASS／内部設備WAITING_SUPPLY）**：Aの103立体のうち外階段専用35（踏板19、段付桁・基礎等16）は旧成果のまま保存。A専用の木材0.79065 m³と石0.03423 m³はCAD外形体積。Bは既存住体68（既存架構39、第15便屋根23、石座等6）と入口据え石1、69立体。新規外部木材0、将来の内部木材・降雨・日常維持管理・史料適合は比較未完。Bの下階から上階の候補高低差3.3 m。閲覧時は青い点線で未実装経路を区別し、床板は閉じたまま。Aの階段を現地から撤去したと主張しない。
- 監査：FreeCAD(OCCT) 69立体再読込とSTEPの寸法・体積指紋一致、全2346候補対で意図しない体積交差ゼロ。入口予約体積に既存CAD干渉なし。予約を東へ1.02 m誤移動した対照は南東柱と交差。Blender再読込からGLBのA104／B70メッシュ（各地表1）・部品名・CAD平行境界を31 µm以内で確認。iPhone Safari／Windows Edge実機は未検証。正式Actions、受入、マージ、公開は別判断。
- Windowsの鑑賞は単一HTMLをダウンロードしてEdge/Chromeで開く。ZIP展開やHTTPサーバー不要。レンダリング不可時は下部の比較画像。PNG比較は同じカメラ・照明。合成の史跡外部視点ではない。

## 再生成（Work Cloud Debian、FreeCAD Python、Blender 4.3、Node/esbuild、Three.js vendored）

```sh
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 build.py /path/to/unpacked-88 /path/to/output
blender -b -t 6 --python-exit-code 2 -P export.py -- /path/to/output
/usr/bin/python3 section.py /path/to/output
convert /path/to/output/compare-A.png -strip -quality 84 /path/to/output/compare-A.jpg
convert /path/to/output/compare-B.png -strip -quality 84 /path/to/output/compare-B.jpg
node bundle.mjs /path/to/output /path/to/esbuild /path/to/vendor
PW_MODULE=/path/to/playwright CHROME=/path/to/chromium WEBKIT=/path/to/pw_run.sh node browser.cjs /path/to/output
```
