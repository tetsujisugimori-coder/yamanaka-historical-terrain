"""R10 DEM-A TIN: read-only SHA lock, profile and exact footprint extrema."""
from pathlib import Path
from hashlib import sha256
import math
from osgeo import gdal
ORIGIN=(44862.121277226666,-93478.07235405142)
PIN='4da1dea8ef87e7bb0dbeb3a0edbf9959f2e93b5753343bb9224eee44bd10c850'
def area(p):
 return abs(sum(x*v-y*u for (x,y),(u,v) in zip(p,p[1:]+p[:1])))*.5
def cross(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def clip(p,t):
 for a,b in zip(t,t[1:]+t[:1]):
  q=[]
  for x,y in zip(p,p[1:]+p[:1]):
   d,e=cross(a,b,x),cross(a,b,y)
   if d>=-1e-12:q.append(x)
   if (d>=-1e-12)!=(e>=-1e-12): q.append(tuple(i+d/(d-e)*(j-i) for i,j in zip(x,y)))
  p=q
 return p
class Terrain:
 def __init__(self,p):
  if sha256(Path(p).read_bytes()).hexdigest()!=PIN: raise ValueError('wrong DEM bytes')
  gdal.UseExceptions()
  d=gdal.Open(str(p)); t=d.GetGeoTransform()
  if t[1:3]!=(1.,0.) or t[4:]!=(0.,-1.) or d.GetSpatialRef().GetAuthorityCode(None)!='6676': raise ValueError('wrong DEM conventions')
  self.x=t[0]+.5-ORIGIN[0]; self.s=ORIGIN[1]-t[3]+.5
  band=d.GetRasterBand(1); self.a=band.ReadAsArray();self.n=band.GetNoDataValue()
 def cells(self,i,j):
  a=self.a
  if i<0 or j<0 or i+1>=a.shape[1] or j+1>=a.shape[0]: raise ValueError('coverage outside fixed terrain')
  vs=tuple(float(v) for v in (a[j,i],a[j,i+1],a[j+1,i],a[j+1,i+1]))
  if any(not math.isfinite(v) or v==self.n for v in vs): raise ValueError('terrain void')
  return vs
 def interp(self,x,s):
  i,j=math.floor(x-self.x),math.floor(s-self.s); u,v=x-self.x-i,s-self.s-j
  a,b,c,d=self.cells(i,j)
  return a+u*(b-a)+v*(c-a) if u+v<=1 else d+(1-u)*(c-d)+(1-v)*(b-d)
 def region(self,p,plane=lambda x,s:0):
  x0,s0=self.x,self.s
  mi=[math.floor(min(v[k] for v in p)-q) for k,q in enumerate((x0,s0))]
  ma=[math.ceil(max(v[k] for v in p)-q) for k,q in enumerate((x0,s0))]
  sums=[]
  for i in range(mi[0],ma[0]):
   for j in range(mi[1],ma[1]):
    x,s=x0+i,s0+j
    for t in ([(x,s),(x+1,s),(x,s+1)],[(x+1,s),(x+1,s+1),(x,s+1)]):
     c=clip(p,t)
     if len(c)>2 and area(c)>1e-10:
      self.cells(i,j)
      vals=[plane(x,s)-self.interp(x,s) for x,s in c]
      sums.append((area(c),min(vals),max(vals)))
  cover=sum(z[0] for z in sums); tot=area(p)
  if abs(cover-tot)>1e-7 or not sums: raise ValueError('partial TIN coverage')
  return {'areaM2':tot,'coverageM2':cover,'deltaMinM':min(v[1] for v in sums),'deltaMaxM':max(v[2] for v in sums)}
