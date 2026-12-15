"""Recorded reproduction assertions; does not assign civil engineering acceptance."""
import csv, decimal, json
from pathlib import Path
root=Path(__file__).parent
doc=json.loads((root/'civil-results.json').read_text())
csv_rows=list(csv.DictReader((root/'civil-results.csv').open()))
assert len(csv_rows)==len(doc['cases'])==8
assert doc['overlap_n']==1025 and doc['max_overlap_delta_mm']<1e-6
from math import isclose
for c,d in zip(doc['cases'],csv_rows):
 assert c['id']==d['id'] and len(c['profile'])==25
 assert c['cutM3']>=0 and c['fillM3']>=0
 assert len({len(row) for row in c['profile']})==1
 assert all(isclose(float(d[k]),c[k],rel_tol=1e-12) for k in ('cutM3','fillM3','terminalRoadGapMm'))
 assert isclose(max(abs(r[2]-r[3]) for r in c['profile'][-1] if abs(r[4])<=.6)*1000,c['terminalRoadGapMm'],abs_tol=1e-6)
 assert c['terminalRoadGapMm']>50 and c['terminalCenterGapMm']<1e-6
 assert c['outfall'].startswith('UNKNOWN') and all(r[0][2]==r[0][3] and r[-1][2]==r[-1][3] for r in c['profile'])
assert abs(doc['cases'][3]['gradePct'])<abs(doc['cases'][2]['gradePct'])
assert doc['cases'][3]['terminalRoadGapMm']>doc['cases'][2]['terminalRoadGapMm']
print('fixed replay, 8 CSV/full-width interfaces, 8 unresolved outfalls and shoulder endpoints, slope/gap opposing controls PASS (same implementation agent)')
