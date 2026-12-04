import json,unittest,math
from replay import *
class FrameTests(unittest.TestCase):
    def setUp(self): self.p=json.loads((ROOT/'poses.json').read_text())
    def test_anchors(self):
        for d in self.p:
            for x,y in zip(decode(d),d['expected_B_m_rad_s'],strict=True): self.assertAlmostEqual(x,y)
    def test_translation_invariance(self):
        d=self.p[1]; before=decode(d)
        for key in ('foot_W_mm','base_W_mm'): d[key]=[a+b for a,b in zip(d[key],[621,-23,51])]
        self.assertEqual(decode(d),before)
    def test_change_world_basis(self):
        d=self.p[1];before=decode(d); T=[[0,0,1],[1,0,0],[0,1,0]]
        for key in ('foot_W_mm','base_W_mm'):d[key]=mul(T,d[key])
        d['R_WB']=tr([mul(T,c) for c in tr(d['R_WB'])])
        self.assertEqual(decode(d),before)
    def test_reflection(self):
        d=self.p[0];d['R_WB'][0][0]=-1
        with self.assertRaises(ValueError):decode(d)
    def test_bad_scale(self):
        d=self.p[0];d['R_BS'][1][1]=2
        with self.assertRaises(ValueError):decode(d)
    def test_units(self):
        d=self.p[0];d['units'][0]='cm'
        with self.assertRaises(ValueError):decode(d)
    def test_nonfinite(self):
        d=self.p[1];d['gyro_S_deg_s'][1]=math.nan
        with self.assertRaises(ValueError):decode(d)
    def test_faults_detectable(self):
        for fault in ['scale','point','transpose']:
            self.assertTrue(any(max(abs(a-b) for a,b in zip(decode(d,fault),d['expected_B_m_rad_s']))>.01 for d in self.p))
if __name__=='__main__':unittest.main()
