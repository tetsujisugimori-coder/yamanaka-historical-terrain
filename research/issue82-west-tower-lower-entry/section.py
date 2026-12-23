"""Measured vertical section from identical #88 X/Y triangulation; no real survey claim."""
import json,sys,math
from pathlib import Path
d=Path(sys.argv[1]);c=json.loads((d/'check.json').read_text());s=json.loads((d/'scene.json').read_text())
t=s['terrain_full']; z=t['z']; rows,cols=t['shape']
def height(e,n):
 u=(e-t['x0'])/t['spacing'];v=(n-t['y0'])/t['spacing'];i=int(u);j=int(v);x=u-i;y=v-j
 a,b,k,l=z[j*cols+i],z[j*cols+i+1],z[(j+1)*cols+i],z[(j+1)*cols+i+1]
 return s['datum_m']+(a+(b-a)*x+(l-b)*y if x>=y else a+(l-k)*x+(k-a)*y)
ec,n0,n1 = c['entry_ground_center_e_m'], c['start_landing_n_m'], c['south_threshold_n_m']
ref=c['threshold_abs_m'];lower=height(ec,n0)
axisx=lambda n: 40+(n+.35)/(n1+.35)*630
axisz=lambda h: 218-(h-552.96)*990
nodes=[-.35]+[float(i)/4 for i in range(-1,24) if -.35 < i/4 < n1]+[n1]
profile=[(x,height(ec,x)) for x in nodes]; pts=lambda v:' '.join(f'{axisx(x):.1f},{axisz(h):.1f}' for x,h in v)
poly=[(n0,lower),(n1,ref),(n1,height(ec,n1)-.012),(n0,height(ec,n0)-.012)]
y=5.67;top=lower+(ref-lower)*(y-n0)/(n1-n0);w=c['width_landing_m']
cx=lambda x: 385+205*(x-ec);cz=lambda h:410-(h-553.035)*1000
p2=lambda a:' '.join(f'{cx(x):.1f},{cz(h):.1f}' for x,h in a)
ground2=[(ec+float(i)/100,height(ec+float(i)/100,y)) for i in range(-150,151,5)]
poly2=[(ec-w/2,top),(ec+w/2,top),(ec+w/2,height(ec+w/2,y)-.012),(ec-w/2,height(ec-w/2,y)-.012)]
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="750" height="480" viewBox="0 0 750 480"><rect width="100%" height="100%" fill="#faf4e4"/><g font-family="sans-serif" fill="#2a2016"><text x="30" y="38" font-size="22">西櫓・下階入口の断面（固定推定C、鉛直拡大）</text>
<text x="35" y="77" font-size="15">縦断 E −131.000 m　南・旧通路との分岐 → 下階入口</text><polyline points="{pts(profile)}" fill="none" stroke="#785936" stroke-width="3"/><polygon points="{pts(poly)}" fill="#b8b4a5" stroke="#514e42" stroke-width="2"/>
<path d="M{axisx(n1):.1f} {axisz(ref):.1f} L{axisx(n1)+52:.1f} {axisz(ref):.1f}" stroke="#336990" stroke-width="3" stroke-dasharray="7 4"/><text x="519" y="{axisz(ref)-10:.1f}" font-size="14">敷居候補 {ref:.3f} m</text><text x="512" y="149" font-size="13">地表差 {c["natural_threshold_gap_mm"]:.1f} mm</text>
<text x="40" y="247" font-size="13">分岐点 N −0.350 m</text><text x="555" y="247" font-size="13">長さ0.75 mの石1点</text>
<text x="35" y="302" font-size="15">横断 N {y:.3f} m、石幅{w:.2f} m。茶＝旧地表、灰＝今回の接地石</text>
<polyline points="{p2(ground2)}" fill="none" stroke="#785936" stroke-width="3"/><polygon points="{p2(poly2)}" fill="#b8b4a5" stroke="#514e42" stroke-width="2"/><path d="M{cx(ec-w/2):.1f} 427 L{cx(ec+w/2):.1f} 427" stroke="#336990" stroke-width="2"/><text x="330" y="448" font-size="13">12 mm 模型根入れ</text></g></svg>'''
(d/'section.svg').write_text(svg)
