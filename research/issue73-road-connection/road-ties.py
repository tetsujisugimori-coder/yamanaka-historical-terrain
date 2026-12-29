"""Independent sample of GSI Z18 map/photo tie hypotheses and fixed PR78 1m DEM.
Use /usr/bin/python3; input dem.tif extracted unchanged from fixed Git tree.
No image or map is embedded in the result.
"""
from math import atan,degrees,floor,pi,sinh,hypot
import json,sys
from osgeo import gdal,osr
gdal.UseExceptions()
ds=gdal.Open(sys.argv[1] if len(sys.argv)>1 else 'dem.tif')
a=ds.ReadAsArray();west,pixx,_,north,_,pixy=ds.GetGeoTransform()
origin_e,origin_n=44671.121277226666,-93513.07235405142
wgs=osr.SpatialReference();wgs.ImportFromEPSG(4326);wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
local=ds.GetSpatialRef();local.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
t=osr.CoordinateTransformation(wgs,local)
def ll(tx,ty,x,y):
 return [(tx+x/256)/2**18*360-180,degrees(atan(sinh(pi*(1-2*(ty+y/256)/2**18))))]
def sample(e,n):
 tx=(e-west)/pixx-.5;ty=(n-north)/pixy-.5
 i,j=floor(tx),floor(ty);u,v=tx-i,ty-j;aa=a[j:j+2,i:i+2]
 if aa.shape!=(2,2) or (aa==-9999).any(): return None
 return float((1-v)*((1-u)*aa[0,0]+u*aa[0,1])+v*((1-u)*aa[1,0]+u*aa[1,1]))
ep=[
 ('T1 model southeast rim candidate',232281,103696,94,45),
 ('T1 earlier upstream lip / sensitivity only',232281,103696,72,45),
 ('T1 near bend approximate center',232281,103696,79,45),
 ('T2 south bend track approximate center',232281,103696,60,78),
 ('T3 upper endpoint mapped under canopy / weaker',232281,103696,118,29),
 ('west loop roadway / weak photo concordance',232280,103695,137,178),
 ('north dashed path / not vehicle roadway',232281,103694,70,135),
]
d={'P3':{'local_E_N_m':[-9.25,-6],'DEM_A1_bilinear_m':sample(origin_e-9.25,origin_n-6)},'T':[]}
for name,tx,ty,x,y in ep:
 lon,lat=ll(tx,ty,x,y);E,N,_=t.TransformPoint(lon,lat)
 le,ln=E-origin_e,N-origin_n
 d['T'].append(dict(tie=name, tile=[18,tx,ty],pixel=[x,y],LonLat=[lon,lat],
     local_E_N_m=[le,ln],DEM_A1_bilinear_m=sample(E,N),plan_distance_to_P3_m=hypot(le+9.25,ln+6)))
print(json.dumps(d,indent=2,ensure_ascii=False))
