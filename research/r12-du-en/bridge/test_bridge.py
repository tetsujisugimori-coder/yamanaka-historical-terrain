"""R12 bridge author checks; independent reviewer must not reuse these as oracle."""
import copy, hashlib, json, math, struct, unittest, xml.etree.ElementTree as ET
from pathlib import Path
from bridge import *
D=Path('out'); J=json.loads((D/'bridge.json').read_text()); C={x['id']:x for x in J['candidates']}
class Checks(unittest.TestCase):
 def test_four_candidates_and_nonadoption(self):
    self.assertEqual(list(C),['BR-A','BR-B','BR-C','BR-D'])
    self.assertTrue(all(c['metrics']['structural']=='UNKNOWN' and c['metrics']['connection']=='UNKNOWN' and c['metrics']['fieldAdoption']=='HOLD' for c in C.values()))
 def test_common_geometry(self):
    A=J['axis']['origin'];U=J['axis']['unit'];L=J['axis']['lateral']
    for c in C.values():
      for s,r in zip(J['commonSections'],c['sections']):
        self.assertEqual((s['id'],s['station']),(r['id'],r['station']))
        for q,x,y,g in r['ground']:
          self.assertAlmostEqual(x,A[0]+U[0]*s['station']+L[0]*q,places=10)
          self.assertAlmostEqual(y,A[1]+U[1]*s['station']+L[1]*q,places=10)
 def test_c_coverage(self):
    self.assertIsNone(C['BR-C']['sections'][0]['worstStepM'])
    self.assertIsNone(C['BR-C']['metrics']['commonWorstStepM'])
    self.assertEqual(C['BR-C']['metrics']['commonEndpointStudy'],'PARTIAL')
 def test_b_band_not_relabelled(self):
    b=C['BR-B']['metrics']
    self.assertEqual(b['spanM'],8.4)
    self.assertAlmostEqual(b['oldR11ComparisonM'],.06920431556,places=10)
    self.assertLess(b['nativeWorstStepM'],b['oldR11ComparisonM'])
 def test_independent_states(self):
    self.assertLess(C['BR-B']['metrics']['minWoodM'],0)
    self.assertGreater(C['BR-C']['metrics']['minWoodM'],.010)
    d=C['BR-D']['metrics']
    self.assertGreaterEqual(d['minWoodM'],.014-1e-8)
    self.assertEqual(d['crownAndCapStudy'],'PASS')
    self.assertEqual(d['approachGradeStudy'],'FAIL')
    self.assertAlmostEqual(d['directBearingM2'],.2312,places=10)
 def test_b_c_uniform_lift_has_no_solution(self):
    for k in ('BR-B','BR-C'):
      self.assertFalse(C[k]['uniformVerticalSensitivity']['overlaps'])
 def test_support_not_ground_approval(self):
    for s in C['BR-D']['seats']:
      self.assertGreater(s['directCrownContactM2'],0)
      self.assertGreater(s['maxPlannedEmbedmentM'],0)
      self.assertEqual(s['baselineGroundFullContactM2'],0)
      self.assertEqual(s['groundBearing'],'UNKNOWN')
      self.assertGreater(s['hypotheticalPreparedSoilBedContactM2'],0)
 def test_exact_triangle_integration_two_signs(self):
    class Flat:
      x=s=0
      def interp(self,x,y):return 1.
    p=[(0,0),(1,0),(1,1),(0,1)]
    a=exact_amount(Flat(),p,lambda x,y:.5+x)
    self.assertAlmostEqual(a['cutM3'],.125,places=13)
    self.assertAlmostEqual(a['fillM3'],.125,places=13)
    self.assertEqual(a['footprintM2'],1)
 def test_triangle_section_breakpoints(self):
    class Fake:
      x=s=0
      def interp(self,x,y):return max(0,x+y-1)
    f=lambda station,q:(q,station)
    points=heightrow(Fake(),f,.2,.1,1.05)
    self.assertEqual([round(a[0],4) for a in points],[.1,.8,1.,1.05])
 def test_cad_mesh_payload_faces_positions(self):
    for c in C.values():
      gi=(D/(c['id']+'.glb')).read_bytes(); magic,ver,n=struct.unpack_from('<4sII',gi)
      self.assertEqual((magic,ver,n),(b'glTF',2,len(gi)))
      ln,ty=struct.unpack_from('<I4s',gi,12); self.assertEqual(ty,b'JSON')
      m=json.loads(gi[20:20+ln]); i=m['accessors'][0]; v=m['bufferViews'][i['bufferView']]
      p=struct.unpack_from('<fff',gi,28+ln+v['byteOffset'])
      self.assertLess(math.dist(p,c['parts'][0]['vertices'][0]),.00004)
      self.assertEqual([m['name'] for m in m['meshes']],[p['id'] for p in c['parts']])
      obj=(D/(c['id']+'.obj')).read_text()
      self.assertEqual(sum(r.startswith('f ') for r in obj.splitlines()),6*len(c['parts']))
 def test_negative_wrong_coordinates(self):
    q=json.loads(Path('parameters.json').read_text())
    q['frame']['axisAnchorsE_S'][0][0]+=.08
    with self.assertRaisesRegex(ValueError,'comparison axes mismatch'):build(None,None,q,None)
    q=json.loads(Path('parameters.json').read_text())
    q['commonStationsM'][0]-=.08
    with self.assertRaisesRegex(ValueError,'common comparison station mismatch'):build(None,None,q,None)
 def test_negative_false_dem(self):
    with self.assertRaisesRegex(ValueError,'wrong DEM bytes'):Terrain(Path('parameters.json'))
 def test_negative_unregistered_baseline(self):
    q=json.loads(Path('parameters.json').read_text())
    with self.assertRaisesRegex(ValueError,'missing or reordered R11 candidates'):
      build(None,[{'id':'BR-C'},{'id':'BR-B'},{'id':'BR-A'}],q,None)
 def test_negative_reversed_or_wrong_geometry_faces(self):
    for c in C.values():
      for p in c['parts']:
        edges={}
        for f in p['faces']:
          for a,b in zip(f,f[1:]+f[:1]):
             e=tuple(sorted((a,b))); edges[e]=edges.get(e,0)+1
        self.assertEqual(list(edges.values()),[2]*12)
    p=copy.deepcopy(C['BR-D']['parts'][0])
    p['faces'].pop()
    edges={}
    for f in p['faces']:
      for a,b in zip(f,f[1:]+f[:1]):
        k=tuple(sorted((a,b)));edges[k]=edges.get(k,0)+1
    self.assertNotEqual(list(edges.values()),[2]*12)
 def test_svg_valid(self):
    for p in D.glob('*.svg'): self.assertEqual(ET.parse(p).getroot().tag,'{http://www.w3.org/2000/svg}svg')
if __name__=='__main__':unittest.main(verbosity=2)

