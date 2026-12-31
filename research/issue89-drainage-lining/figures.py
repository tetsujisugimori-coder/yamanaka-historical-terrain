"""Plot measured CAD-plus-terrain cross/longitudinal sections from proof script outputs."""
import sys,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
P=Path(sys.argv[1]);d=json.loads((P/'lining-results.json').read_text())
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
a,b=[p['raw'] for p in d['profile']]
s0=np.asarray(a['station_m']);s1=np.asarray(b['station_m'])+s0[-1]
cols={'ground':'#685843','B':'#1b7398','C':'#b33d29'}
f,ax=plt.subplots(1,2,figsize=(12,4.7),width_ratios=[1.2,1])
f.patch.set_facecolor('#fbfaf7')
for q in ax:q.set_facecolor('#fbfaf7');q.grid(alpha=.15)
for p,ss in [(a,s0),(b,s1)]:
 for k,name,width in [('ground','A 素掘り',3),('B','B 部分石張り',1.9),('C','C 小段（不採用）',1.0)]:
  z=np.asarray(p[k+'_z_m'])
  ax[0].plot(ss,z+d['origin_ENH'][2],lw=width,color=cols[k],ls='--' if k=='C' else '-',label=name if p is a else None)
slope=(s1>=s0[-1]+.48)&(s1<=s0[-1]+.92)
for k,name,width in [('ground','A',3),('B','B',1.9),('C','C',1.6)]:
 ax[1].plot(s1[slope]-s0[-1],np.asarray(b[k+'_z_m'])[slope]+d['origin_ENH'][2],lw=width,color=cols[k],ls='--' if k=='C' else '-')
ax[0].axvline(s0[-1],c='#6f7f81',ls=':',lw=1);ax[0].text(s0[-1]+.15,543.05,'出口',fontproperties=font,color='#4c5a61')
ax[0].legend(prop=font,loc='lower left')
ax[0].set(xlim=(0,s1[-1]+.05))
ax[0].set_xlabel('北回り側溝始点からの平面距離（m）',fontproperties=font)
ax[1].set_xlabel('出口からの平面距離（m）',fontproperties=font)
ax[0].set_ylabel('模型標高（m）',fontproperties=font)
ax[0].set_title('側溝から下流へ（計 9.539 m）',fontproperties=font)
ax[1].set_title('小段を置いた場合の局所的な逆勾配',fontproperties=font)
for q in ax:
 for sp in ['top','right']:q.spines[sp].set_visible(False)
f.suptitle('山中城・西木戸口 | 固定地形に重ねた CAD 石材の縦断比較',fontproperties=font,fontsize=15)
f.text(.1,.015,'模型の 2 mm 刻み標本。地形無改変。流量・侵食・実放流先は未確認。',fontproperties=font,fontsize=9,color='#4c5a61')
f.tight_layout(rect=(0,.045,1,.94))
plt.rcParams['svg.fonttype']='path'
f.savefig(P/'section-comparison.svg');f.savefig(P/'section-comparison.png',dpi=150)
