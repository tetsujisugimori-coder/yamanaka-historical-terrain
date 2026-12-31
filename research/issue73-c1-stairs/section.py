"""Produce an SVG elevation cut from the fixed 5 m A, C, C1 and B1 dimensions."""
import sys,json
from pathlib import Path
base,geometry,dest=map(Path,sys.argv[1:4]);d=json.loads((geometry/'stairs.json').read_text())['designs']['B1']
p=json.loads((base/'proposal/c-fnd.json').read_text())['candidates']['C1']['profile']
def line(values):
 return ' '.join(f'{80+(x+8)*54:.2f},{364-(z-541)*35:.2f}' for x,z in values if z is not None)
styles=['#975c2f','#2f6141','#627eb8']
profiles=[]
for i,color in enumerate(styles):profiles.append(f'<polyline points="{line((x,zz[i]) for x,zz in p)}" fill="none" stroke="{color}" stroke-width="2"'+(' stroke-dasharray="5 4"' if i==2 else '')+'/>')
profiles.append(f'<polyline points="{line(d["profile"])}" fill="none" stroke="#c83925" stroke-width="3"/>')
labels=[]
for n in range(541,552):
 y=364-(n-541)*35;labels.append(f'<line x1="80" y1="{y}" x2="944" y2="{y}" stroke="#e7e2d8"/><text x="18" y="{y+4}" fill="#414441">{n} m</text>')
dest.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 476" aria-label="Centerline section C1 and stairs"><rect width="980" height="476" fill="#f9f6ef"/><g font-family="sans-serif" font-size="15">{"".join(labels)}{"".join(profiles)}<line x1="512" y1="30" x2="512" y2="421" stroke="#31352e" stroke-dasharray="3 4"/><text x="522" y="26">Gate centre</text><text x="82" y="419">West / outside</text><text x="835" y="419">East / inside</text><text x="82" y="452" fill="#c83925">B1 stair</text><text x="207" y="452" fill="#2f6141">C1 planned cut</text><text x="358" y="452" fill="#975c2f">Previous estimated C</text><text x="576" y="452" fill="#627eb8">Current terrain A (5 m display mesh)</text></g></svg>')
