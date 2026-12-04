import os, sys
os.environ.setdefault('MPLCONFIGDIR','/tmp/nishi/terrain/matplotlib')
from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from scipy.interpolate import RegularGridInterpolator
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
P=Path(__file__).parent
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(font)
plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
plt.rcParams['axes.unicode_minus']=False
plt.rcParams.update({'axes.facecolor':'#faf8ef','figure.facecolor':'#faf8ef','axes.titleweight':'bold','axes.labelcolor':'#202d30','text.color':'#202d30','axes.titlesize':13})
d=json.load(open(P/'placement.json')); raw=np.load(P/'terrain.npz'); x,y=raw['x'],raw['y']; a=d['adopted']['model']; r=d['gate_connection']; p=np.array(r['profile_ENH_s_m'])
fig,(ax,bx)=plt.subplots(1,2,figsize=(12.8,6.6),constrained_layout=True,gridspec_kw={'width_ratios':[1.6,1]})
fig.suptitle('山中城 西櫓：原寸試作の配置と地形',fontsize=21)
z=raw['z']; f=ax.contourf(x,y,z,np.arange(537,567,.55),cmap='gist_earth',extend='both')
cl=ax.contour(x,y,z,np.arange(542,566,2),colors='#364844',alpha=.7,linewidths=.6);ax.clabel(cl,fmt='%gm',fontsize=7)
ln=ax.plot(p[:,0],p[:,1],color='#e99536',lw=3,label='新しい参考動線')[0]
ax.scatter(*p[0,:2],s=20,color='white',edgecolor='black',zorder=5); ax.annotate('西木戸口 D3\n既存接続端',p[0,:2],xytext=(-184,-41),color='white',fontsize=9)
ax.scatter(-131,7,s=18,color='#e85344');ax.annotate('西櫓 P0\n推定上の位置',(-131,7),xytext=(-127,11),fontsize=9)
ax.text(-195,30,'N ↑',weight='bold',color='white',fontsize=11);ax.plot([-189,-179],[-28,-28],lw=2,color='white');ax.text(-189,-27,'10 m',color='white',fontsize=8)
ax.set_title('推定 C と D3 の展示用接続');ax.set_xlabel('景観座標 東 E (m)');ax.set_ylabel('景観座標 北 N (m)');ax.set_aspect('equal');ax.set_xlim(-198,-102);ax.set_ylim(-43,33)
bx.contourf(x,y,raw['z_c'],np.arange(552.85,553.35,.015),cmap='summer',extend='both')
cl=bx.contour(x,y,raw['z_c'],np.arange(552.9,553.3,.05),colors='white',alpha=.9,linewidths=.7); bx.clabel(cl,fmt='%.2f m',fontsize=7)
for q in d['placements']['C']:
 ex,ny,th=q['e_m'],q['n_m'],np.deg2rad(q['yaw_deg']);u=np.array([-1.05,1.05,1.05,-1.05,-1.05]);v=np.array([-1.05,-1.05,1.05,1.05,-1.05]);bx.plot(ex+u*np.cos(th)-v*np.sin(th),ny+u*np.sin(th)+v*np.cos(th),lw=2,color='#a5232f' if q['id']=='P0' else '#464d76');bx.text(ex+1.5,ny,q['id'],fontsize=8)
rfx=np.array(d['archaeological_size_outline_EN']);bx.plot(rfx[:,0],rfx[:,1],color='#873917',ls='--',lw=1.3,label='3.0 × 2.6 m 原資料寸法')
bx.scatter([s['e_m'] for s in a['supports']],[s['n_m'] for s in a['supports']],color='#8e0b1a',s=19,zorder=5)
bx.set_title('候補3案・6支持・考古学比較枠');bx.set_xlim(-139,-121); bx.set_ylim(-2,18);bx.set_aspect('equal');bx.set_xlabel('景観座標 東 E (m)');bx.legend(loc='upper right',fontsize=8)
fig.savefig(P/'terrain-plan.png',dpi=175);plt.close(fig)
fig,(ax,bx)=plt.subplots(2,1,figsize=(11.8,8.2),constrained_layout=True)
fig.suptitle('西木戸口から西櫓への参考導線と基礎の断面',fontsize=19)
foA=RegularGridInterpolator((y,x),raw['z_a']); hz=foA(p[:,1::-1])
ax.plot(p[:,3],p[:,2],color='#925321',lw=2,label='D3 継ぎ目・推定 C 上の導線');ax.plot(p[:,3],hz,ls='--',color='#227783',label='現況 A1 比較（地表）')
s=r['stairs']; q=np.linspace(p[-1,3],p[-1,3]+(s['end'][1]-s['start'][1]),s['risers']+1);dh=np.linspace(s['start'][2],s['end'][2],s['risers']+1)
ax.step(q,dh,where='post',color='#8b233c',lw=2,label='仮設階段（推定・設計値）')
ax.set_ylabel('標高 H (m)');ax.set_xlabel('D3 既存接続端からの距離 (m)');ax.grid(alpha=.25);ax.legend(loc='upper left',fontsize=8)
t=np.linspace(-134.2,-127.8,257); sa=np.full_like(t,5.95)
foC=RegularGridInterpolator((y,x),raw['z_c'])
ca=foC(np.column_stack((sa,t)));aa=foA(np.column_stack((sa,t)))
bx.plot(t+131,ca,color='#925321',lw=2,label='推定 C')
bx.plot(t+131,aa,color='#227783',ls='--',lw=1.6,label='現況 A1・同座標（不配置）')
bx.axhline(a['base_height_m'],color='#7c7e70',lw=1,ls=':',label='架構設計底面')
for s in a['supports']:
 if abs(s['n_m']-5.95)>.2:continue
 bx.add_patch(Rectangle((s['e_m']+131-s['contact_width_m']/2,s['proxy_bottom_m']),s['contact_width_m'],s['proxy_top_m']-s['proxy_bottom_m'],facecolor='#b9b1a1',edgecolor='#532c1a'))
bx.set_ylim(min(aa)-.07,a['base_height_m']+.2);bx.set_xlim(-3.2,3.2);bx.legend(loc='lower right',fontsize=8);bx.grid(alpha=.25)
bx.set_xlabel('西櫓中心から東西距離 (m)');bx.set_ylabel('標高 H (m)');bx.set_title('南側柱列の局所断面：支持は模型だけ、地盤強度は未評価')
fig.savefig(P/'terrain-sections.png',dpi=175);plt.close(fig)
