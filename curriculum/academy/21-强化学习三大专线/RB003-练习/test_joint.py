import math,unittest
from joint import *
class T(unittest.TestCase):
    def setUp(self): self.d=record()
    def test_flexion_without_roundtrip(self):
        for a in self.d['samples']:
            j=self.d['joints'][a['axis']]
            self.assertAlmostEqual(state(a['count'],j),a['ref_rad'])
    def test_command_without_roundtrip(self):
        for a in self.d['samples']:
            self.assertEqual(command(a['ref_rad'],self.d['joints'][a['axis']]),a['count'])
    def test_interior_quantization(self):
        for j in self.d['joints'].values():
            for q in (0.023,0.125,0.5,0.78,1.832):
                self.assertLessEqual(abs(state(command(q,j),j)-q),math.pi/j['period']+1e-12)
    def test_half_turn_and_outside(self):
        j=self.d['joints']['right_knee']
        with self.assertRaises(ValueError):state((4000+2048)%4096,j)
        with self.assertRaises(ValueError):command(0.5+math.pi,j)
    def test_invalid_count(self):
        j=self.d['joints']['right_knee']
        for c in (4096,-1,1.2,True):
            with self.assertRaises(ValueError):state(c,j)
    def test_fault_hidden_at_datum(self):
        j=self.d['joints']['right_knee']
        self.assertEqual(state(4000,j,'same_sign'),0.5)
        self.assertLess(state(3744,j,'same_sign'),0.5)
        self.assertGreater(state(3744,j),0.5)
if __name__=='__main__': unittest.main()
