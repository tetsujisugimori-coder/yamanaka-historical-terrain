"""D-axis sensitivity: extend only the study bank, not the deck or adopted design."""
import argparse,csv,json
from pathlib import Path
from bridge import Terrain,heightrow,exact_amount,PIN
def run(dem,bridge_json,output):
 t=Terrain(dem); j=json.loads(bridge_json.read_text())
 c=j['candidates'][-1]; a=j['axis']['origin']; u=j['axis']['unit']; l=j['axis']['lateral']
 f=lambda s,q:(a[0]+u[0]*s+l[0]*q,a[1]+u[1]*s+l[1]*q)
 qa,qb=c['q']-c['width']/2,c['q']+c['width']/2
 rows=[]
 for bank in c['banks']:
  side=bank['id']; s0=bank['station']; z0=bank['innerY']; portal=bank['portalStation']; sign=-1 if side.endswith('W') else 1
  for delta in (0,.5,1,1.5,2,2.5,3):
   s=portal+sign*delta; gs=[p[3] for p in heightrow(t,f,s,qa,qb)]; low,high=min(gs),max(gs)
   half=0.5*(high-low); z=(low+high)/2
   grade=100*(z0-z)/abs(s-s0)
   terrain_volume=exact_amount(t,[f(p,q) for p,q in [(min(s,s0),qa),(max(s,s0),qa),(max(s,s0),qb),(min(s,s0),qb)]],
                               lambda x,y:z+(z0-z)*(((x-a[0])*u[0]+(y-a[1])*u[1])-s)/(s0-s))
   allowed=half<=j['controls']['stepToleranceM'] and abs(grade)<=j['controls']['maxGradePct']
   rows.append((side,s,delta,abs(s-s0),half,grade,terrain_volume['cutM3'],terrain_volume['fillM3'],allowed))
 with output.open('w',newline='',encoding='utf-8-sig') as fp:
  w=csv.writer(fp)
  w.writerow(['bank','candidatePortalStationM','extraLengthM','hypotheticalTransitionLengthM','minimaxHorizontalTieM','gradeMagnitudePct','cutM3','fillM3','passesBothResearchThresholds'])
  w.writerows(rows)
 for side in ('D-BANK-W','D-BANK-E'):
  got=[r for r in rows if r[0]==side and r[-1]]
  print(side,'earliest finite sample',got[0] if got else None)
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dem',type=Path);p.add_argument('bridge',type=Path);p.add_argument('output',type=Path)
 a=p.parse_args();run(a.dem,a.bridge,a.output)

