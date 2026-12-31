"""Derived research figures; not original map or known historic route."""
import json,sys
from pathlib import Path
import numpy as np
from matplotlib import pyplot as plt,font_manager
from scipy.interpolate import RegularGridInterpolator
g,o=map(Path,sys.argv[1:3]);o.mkdir()
d=json.loads((g/'approach.json').read_text());a=np.load(g/'surfaces.npz')
Z=d['origin_E_N_H_m'][2];X,Y=a['E'],a['N']
fname=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
if fname.exists():
 font_manager.fontManager.addfont(fname)
 plt.rcParams['font.family']=font_manager.FontProperties(fname=str(fname)).get_name()
plt.rcParams['axes.unicode_minus']=False
route=np.array([r[:4] for r in d['options']['R5']['route']])
grid=lambda k:RegularGridInterpolator((Y[:,0],X[0]),a[k]+Z,bounds_error=False)
fig,axes=plt.subplots(1,3,figsize=(16,5.8),layout='constrained')
def m(ax,title):
 ax.plot(route[:,1],route[:,2],lw=1.8,color='#FEC76F',label='R5')
 ax.scatter([0],[0],marker='s',color='#f7eee0',edgecolor='#122b26',linewidth=1,zorder=6);ax.annotate('門',(0,0),xytext=(4,7),textcoords='offset points',color='white',weight='bold')
 for name,p in d['start_candidates'].items():
  u,v=p['E_N_m'];ax.scatter(u,v,s=18,c='white',zorder=5);ax.annotate(name,(u,v),xytext=(5,1),textcoords='offset points',fontsize=9,color='white')
 ax.set(xlabel='東の正方向 [m]',ylabel='北の正方向 [m]',aspect='equal',title=title)
for k,ax,title in zip(('A','C'),axes[:2],('現況DEM1A [m]','既存推定C [m]')):
 cm=ax.contourf(X,Y,a[k]+Z,25,cmap='viridis')
 ax.contour(X,Y,a[k]+Z,np.arange(530,556,1),colors='#353035',alpha=.5,linewidths=.55)
 m(ax,title);fig.colorbar(cm,ax=ax,shrink=.62)
dy,dx=np.gradient(a['C'],d['grid_pitch_m'])
v=axes[2].pcolormesh(X,Y,np.hypot(dx,dy)*100,cmap='magma',vmin=0,vmax=135,shading='auto')
m(axes[2],'既存推定Cの地表勾配 [%]');fig.colorbar(v,ax=axes[2],shrink=.62)
fig.savefig(o/'01-survey-plan-grade.png',dpi=155);plt.close(fig)

fig,axes=plt.subplots(1,2,figsize=(12,5.4),layout='constrained')
norm=max(abs(a['R5']-a['B1']).max(),.01);x=axes[0].pcolormesh(X,Y,a['R5']-a['B1'],cmap='coolwarm',vmin=-norm,vmax=norm,shading='auto')
axes[0].plot(route[:,1],route[:,2],color='#1b402c',lw=1.4);axes[0].scatter(0,0,c='black',marker='s')
axes[0].set(aspect='equal',title='仮説造成差：R5 − B1 [m]',xlabel='東 [m]',ylabel='北 [m]',xlim=(-13,5),ylim=(-9,5))
fig.colorbar(x,ax=axes[0],shrink=.67)
axis=np.linspace(-9.5,-6.5,241)
for k,c in [('A','#4480aa'),('C','#264637'),('C1','#cb9844'),('B1','#883983')]:
 axes[1].plot(axis,grid(k)(np.c_[np.zeros_like(axis),axis]),color=c,lw=1.75,label=k)
axes[1].axvspan(-8,-7,color='#f5be70',alpha=.26);axes[1].legend();axes[1].set(xlabel='中心線 E（西 ← / → 東） [m]',ylabel='標高 [m]',title='109.55%区間：西へ下がる')
fig.savefig(o/'02-earthwork-before-after.png',dpi=155);plt.close(fig)

fig,axes=plt.subplots(2,1,figsize=(11,7.6),layout='constrained')
for k,c in [('A','#4480aa'),('C','#5f6d54'),('B1','#929282'),('R5','#476943')]:
 axes[0].plot(route[:,0],grid(k)(route[:,[2,1]]),label=k,lw=1.4,color=c)
axes[0].plot(route[:,0],route[:,3],label='通行面',color='#a45316',lw=2.2)
axes[0].set(xlabel='P3 からの水平累計距離 [m]',ylabel='標高 [m]',title='西木戸口を通る経路全体の縦断（縦方向拡大）');axes[0].legend(ncols=5,fontsize=9)
mid=route[np.argmin(np.abs(route[:,0]-3.))];t=np.linspace(-2,2,65)
s=route[3,1:3]-route[0,1:3];unit=np.array([-s[1],s[0]])/np.linalg.norm(s)
pts=mid[1:3]+t[:,None]*unit
for k,c in [('A','#4480aa'),('C','#5f6d54'),('B1','#929282'),('R5','#476943')]:axes[1].plot(t,grid(k)(pts[:,::-1]),label=k,lw=1.5,color=c)
axes[1].plot([-.75,.75],[mid[3],mid[3]],label='通行面',color='#a45316',lw=2.2)
axes[1].set(title='代表横断：P3から約3 m（参考）',xlabel='中心線からの横距離 [m]',ylabel='標高 [m]');axes[1].legend(ncols=5,fontsize=9)
fig.savefig(o/'03-sections.png',dpi=155)
