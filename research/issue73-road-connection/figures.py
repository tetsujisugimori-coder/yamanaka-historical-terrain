"""Own comparative figures: never reproduce original imagery or source map."""
import json,sys,os
from pathlib import Path
import numpy as np
from matplotlib import pyplot as plt,font_manager
from scipy.interpolate import RegularGridInterpolator
g,o=map(Path,sys.argv[1:3]);o.mkdir()
d=json.loads((g/'road.json').read_text());a=np.load(g/'surfaces.npz');k=d['selected'];v=d['options'][k];H=d['origin_E_N_H_m'][2]
cjk=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
if cjk.is_file():
 font_manager.fontManager.addfont(cjk);plt.rcParams['font.family']=font_manager.FontProperties(fname=str(cjk)).get_name()
plt.rcParams['axes.unicode_minus']=False
X,Y=a['E'],a['N'];x,y=X[0],Y[:,0]
r=np.array([q[:4] for q in v['route']]);T=r[0,1:3];S=r[np.min(np.where(r[:,0]>v['seam_station_m']-.00001)[0]),1:3]
header='西木戸口｜推定模型（史実・現地通行経路ではありません）'
def marker(ax,pos,label,c):
 ax.scatter(*pos,marker='o',s=43,c=c,edgecolors='black',linewidth=.5,zorder=10)
 ax.annotate(label,pos,xytext=(5,7),textcoords='offset points',weight='bold',zorder=11)
def axes(ax,title):
 ax.set(aspect='equal',title=title,xlabel='東 [m]',ylabel='北 [m]');ax.grid(alpha=.12)
fig,axs=plt.subplots(1,2,figsize=(13,7),layout='constrained');fig.suptitle(header,weight='bold')
for ax,key,title in zip(axs,['A',k],['現況1 m DEM（比較元）','造成後の経路・比較案']):
 cm=ax.contourf(X,Y,a[key]+H,24,cmap='terrain',alpha=.65)
 ax.contour(X,Y,a[key]+H,levels=np.arange(520,554,2),colors='#392d20',alpha=.4,linewidths=.55)
 axes(ax,title)
 marker(ax,T,'T1 道路候補','#faf7f0'); marker(ax,S,'P3','#d2e8cb'); marker(ax,(0,0),'門','#eabb6c')
 if key==k:
  for name,row in d['options'].items():
   if 'route' in row:
    pts=np.array([v[:4] for v in row['route']]);ax.plot(pts[:,1],pts[:,2],label=name,linestyle='-' if name==k else '--',color={'D1':'#d29348','D2':'#7858be','D3':'#245b4d'}[name],linewidth=3 if name==k else 1.15)
  ax.legend(loc='upper left')
 else:
  ax.plot(r[:,1],r[:,2],color='#334e45',lw=1.2,label='暫定線');ax.legend(loc='upper left')
 fig.colorbar(cm,ax=ax,label='標高 [m]',shrink=.50)
fig.savefig(o/'01-survey-route-plan.png',dpi=145);plt.close(fig)
p=RegularGridInterpolator((y,x),a['Reference']+H); dem=RegularGridInterpolator((y,x),a['A']+H)
fig,axs=plt.subplots(2,1,figsize=(12,8.1),layout='constrained');fig.suptitle(header,weight='bold')
axs[0].plot(r[:,0],dem(r[:,[2,1]]),label='現況DEM',color='#8c939c',lw=1.4)
axs[0].plot(r[:,0],p(r[:,[2,1]]),label='造成計量の比較基準',color='#235954',lw=1.5)
axs[0].plot(r[:,0],r[:,3],label='通路・階段の上面',color='#b27730',lw=2)
axs[0].axvline(v['seam_station_m'],color='#63865a',linestyle=':',label='P3')
gate=min(r,key=lambda q:abs(q[1])+abs(q[2]))
axs[0].axvline(gate[0],color='#af6c24',linestyle='--',label='門')
axs[0].legend(ncols=4,fontsize=9);axs[0].set(xlabel='T1からの水平累計距離 [m]',ylabel='標高 [m]',title='道路の候補点から城内まで｜縦方向を拡大');axs[0].grid(alpha=.2)
cross=v['cross_sections']; pick=max(cross,key=lambda q:max(row[2]-row[1] for row in q['points']))
for c in [pick,cross[np.argmin([abs(t['at_m']-v['seam_station_m']) for t in cross])]]:
 q=np.array(c['points']);rel=c['deck_m']
 axs[1].plot(q[:,0],q[:,1]-rel,color='#8e9398',linestyle='--',label='前 %.1f m'%c['at_m'])
 axs[1].plot(q[:,0],q[:,2]-rel,linewidth=2,label='後 %.1f m'%c['at_m'])
axs[1].plot([-.75,.75],[0,0],color='#a8662d',linewidth=2,label='幅1.50 m・通路上面')
axs[1].legend(ncols=3,fontsize=9);axs[1].set(xlabel='中心線に直交する距離 [m]',ylabel='通路上面からの高低差 [m]',title='横断比較｜代表盛土断面・P3付近（土留め耐力は未検証）');axs[1].grid(alpha=.2)
fig.savefig(o/'02-longitudinal-cross.png',dpi=145);plt.close(fig)
fig,ax=plt.subplots(1,1,figsize=(9,8),layout='constrained')
m=float(np.max(np.abs(a[k]-a['Reference'])))
im=ax.pcolormesh(X,Y,a[k]-a['Reference'],cmap='coolwarm',vmin=-m,vmax=m,shading='auto')
ax.plot(r[:,1],r[:,2],color='#403b2f',linewidth=1.1)
marker(ax,T,'T1','#faf7f0');marker(ax,S,'P3','#d2e8cb');marker(ax,(0,0),'門','#eabb6c')
axes(ax,'追加造成だけ（旧R5は差に含まない）')
fig.colorbar(im,ax=ax,label='切土（−）／盛土（＋） [m]',shrink=.75)
fig.savefig(o/'03-earthwork-comparison.png',dpi=150)
