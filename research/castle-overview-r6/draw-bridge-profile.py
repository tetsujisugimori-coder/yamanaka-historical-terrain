"""Render authored AY section and plan; no third-party map art."""
import csv,json,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:])
b=json.loads((src/'bridge-r6.json').read_text())
with (src/'bridge-r6-profile.csv').open(newline='') as f:r=list(csv.DictReader(f))
L=b['variants'][0]['metrics']['totalComparisonAxisM']; W=900;H=590;M=85; R=31
X=lambda s: M+(W-M-R)*s/L
Y=lambda h: 257-68*(h-578)
lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d"><title id="t">本丸西堀・R6 架橋案の比較断面と平面</title><desc id="d">現況DEMと現代地図を参照した配置試作。3案とも地面との端部に段差が残る。</desc><rect width="100%" height="100%" fill="#f2eee1"/><g font-family="sans-serif" fill="#16382e">']
def txt(x,y,s,size=15):lines.append(f'<text x="{x}" y="{y}" font-size="{size}">{s}</text>')
def line(x,y,x2,y2,c='#b4b9a7',w=1):lines.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{w}"/>')
def poly(pts,c,w):lines.append(f'<polyline fill="none" stroke="{c}" stroke-width="{w}" points="'+ ' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)+'"/>')
txt(31,38,'本丸西堀｜架橋の比較断面と平面',27)
txt(31,64,'R6 参考模型・未採用　/　現橋を目安に置いた試作。史料原図に基づく測量値ではない。')
txt(31,95,'縦断・標高m')
for h in [578,579,580,581,582]: line(M,Y(h),W-R,Y(h));txt(36,Y(h)+5,str(h))
for key,c,w in [('dem_left_0.75_m','#92a285',1),('dem_right_0.75_m','#92a285',1),('dem_center_m','#335e4a',3)]:
    poly([(X(float(q['station_m'])),Y(float(q[key]))) for q in r],c,w)
color=['#8f4a29','#135c8d','#582d70']
for v,c in zip(b['variants'],color):
    m=v['metrics'];s,e=m['woodRangeStationM'];y=Y(m['woodDeckElevationM'])
    line(X(s),y,X(e),y,c,3)
    for f in m['footing'][::2]:line(X(f['stationM']),y,X(f['stationM']),Y(f['xyzAtCenterDEM'][1]),c,1)
for s in range(0,20,2):line(X(s),Y(578),X(s),Y(578)+5);txt(X(s)-4,280,f'{s}')
txt(690,280,'軸方向距離 m')
txt(35,309,'濃緑：現況DEM中央、淡緑：左右±0.75 m。縦横の縮尺は異なる。')
txt(31,350,'平面・軸に沿った投影（敷地平面図ではない）')
for row,(v,c) in enumerate(zip(b['variants'],color)):
    m=v['metrics'];s,e=m['woodRangeStationM'];cy=391+row*50;line(M,cy,W-R,cy,'#8f9276',2)
    x1,x2=X(s),X(e); thick=m['assumedWidthM']*(W-M-R)/L*.65
    lines.append(f'<rect x="{x1:.2f}" y="{cy-thick/2:.2f}" width="{x2-x1:.2f}" height="{thick:.2f}" fill="{c}" opacity=".88"/>')
    for f in m['footing'][::2]:lines.append(f'<circle cx="{X(f["stationM"]):.2f}" cy="{cy}" r="3.5" fill="#fff9de"/>')
    txt(34,cy+5,v['id'],18)
txt(33,554,'A：土橋候補＋短い木橋　B：木橋主体　C：地形・小規模な仮受け＋木橋　○：仮支持位置')
txt(33,576,'端部段差・支点の歴史的座標・地盤強度・通行性は未確認。全幅盛土橋は不採用。',13)
lines.append('</g></svg>')
out.write_text('\n'.join(lines)+'\n',encoding='utf8')
