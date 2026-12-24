import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from generate import cropped,Ground,geometric_assessment,meshes,sampled

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.t=np.array([[[0,0,2],[2,0,4],[0,2,6]],[[2,0,4],[2,2,8],[0,2,6]]],dtype=float)
        self.gr=Ground(np.array(list(cropped(self.t,(.5,.5,1.5,1.5)))))
    def test_plane_clip_keeps_support(self):
        self.assertAlmostEqual(5,self.gr.sample(1,1))
        self.assertAlmostEqual(6.5,self.gr.sample(1.5,1.5))
        self.assertIsNone(self.gr.sample(.499,1))
    def test_reject_missing_segment(self):
        self.assertEqual('FAIL',geometric_assessment(sampled([(1,1),(3,1)],self.gr))['support'])
    def test_steep_does_not_authorize_walk(self):
        r=geometric_assessment(sampled([(.5,1),(1.5,1)],self.gr))
        self.assertEqual((100,'REQUIRED','NOT_TESTED'),(r['max_abs_grade_pct'],r['multilevel_review'],r['safe_walk']))
    def test_corrupt_and_mismatch_glb_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'bad.glb';f.write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError,'SHA mismatch'): list(meshes(f,expected='x'))
            with self.assertRaisesRegex(ValueError,'bad GLB header'): list(meshes(f))
    def test_control_missing_shared_seam(self):
        other=Ground(np.array(list(cropped(self.t,(.5,.5,.75,1.5)))))
        self.assertIsNotNone(self.gr.sample(1,.9))
        self.assertIsNone(other.sample(1,.9))

if __name__=='__main__':unittest.main()
