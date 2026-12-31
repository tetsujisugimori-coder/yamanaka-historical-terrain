# 西木戸口・門扉の連続角域スクリーニング

山中城 #81 の固定 `877675c8ea71a7bdfad5c5ab04971b083fa571a5 / 70870a8037c4ff726f33c9674cf6ab52a456288c` のD3地面・通路等とC3木柵。門のCADは城郭パーツ第7便の固定 `0779dbe3e3658d9c6899c43957f01ef4f8a538f8 / 45d00cf2e1d1e4bc2455baa90b2775b672bd9092`。報告済み数値は環境再接続前の実行結果。ここにあるスクリプトは再構成、JSONとログは再接続後の新規実行で、旧原物とは別扱い。

|連続角域での下限・検査対象|D4200|D2|
|---|---:|---:|
|地表と扉板の鉛直離隔|116.696 mm|110.161 mm|
|B1踏面・段鼻の離隔|3.309778 m|3.309813 m|
|門前踊り場・境界の離隔|1.935389 m|1.935425 m|
|最も近いC3木柵の離隔|1.505805 m|1.304213 m|
|STEP部材対、うち設計接触|465、38|465、38|
|STEPの正の下限を示した区間／矩形|1549|1489|
|実CADの数値距離照合|1606|1560|
|意図しない体積交差、未認定|0、0|0、0|
|最小STEP離隔下限（数値ガード後）|0.06688 mm|0.01884 mm|

地表：0°〜90°を1°幅区間に分割し、左右各10動作部材（板6・桟2・ピン2）を各中央姿勢の凸包から最大XY移動量と1 µmガードだけ膨張。三角形の地表を膨張凸包で切り取り、地表の最高と部材最低の鉛直差を算定。固定路面・階段・木柵は3D境界箱の下限。上表は厳密な最短離隔の測定値ではない。

門内部：左右を別に0°〜90°とし、部材対を適応分割。中央姿勢の箱間距離または実STEPの面間距離から各部材の移動上限と0.02 mmを控除した正の下限を証拠に使用。剛に相対位置が固定された指定接触は面積と体積を別に検査。誤って横桟を中心側に100 mm動かした対照は1,530,000 mm³の交差を実CADで検出。地表一律+500 mm対照は非接触認定拒否。CADカーネルの厳密数値誤差の証明、現地安全・軸受耐力・実物の開閉、摩耗や沈下は検査範囲外。

Work Cloud: Python・NumPy・FreeCAD/OpenCascadeで実行。

```sh
/usr/bin/python3 sweep_scene.py FIXED_YAMANAKA_CHECKOUT EXTRACTED_PR81_VIEWER scene-rerun.json
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 sweep_cad.py CASTLE_WAVE7_CHECKOUT cad-rerun.json
/usr/bin/python3 compare_drain.py FIXED_YAMANAKA_CHECKOUT BASE_D3_GLB NEW_D3_GLB drain-rerun.json --overlay NEW_DRAIN_EARTH_GLB --overlay NEW_DRAIN_STONE_GLB
```
