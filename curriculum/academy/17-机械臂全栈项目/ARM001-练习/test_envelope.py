import math, unittest
from envelope import Task, Result as R, evaluate as ev
class Envelope(unittest.TestCase):
    def test_scalar_reference(self):
        for t,x,lo,hi,c in [(Task(170,0),150,146,154,R.INSIDE),(Task(215,0),195,191,199,R.MIXED),
                             (Task(223,0),203,199,207,R.OUTSIDE),(Task(45,0),25,21,29,R.MIXED),
                             (Task(30,0),10,6,14,R.OUTSIDE)]:
            w,i,k=ev(t); self.assertAlmostEqual(w[0],x); self.assertEqual(i,(lo,hi)); self.assertEqual(k,c)
    def test_orientation(self):
        self.assertEqual(ev(Task(190,0,0))[2], R.INSIDE)
        self.assertEqual(ev(Task(190,0,180))[2], R.OUTSIDE)
    def test_inclusive_edges(self):
        self.assertEqual(ev(Task(219,0))[2],R.MIXED) # lo equals upper reach
        self.assertEqual(ev(Task(41,0))[2],R.MIXED)  # hi equals lower reach
        for x in (45,215): self.assertEqual(ev(Task(x,0,0,0))[2],R.INSIDE)
    def test_disk_contains_origin(self):
        self.assertEqual(ev(Task(20,0,0,5))[1],(0,5))
        self.assertEqual(ev(Task(20,0,0,5),100,100)[2],R.INSIDE)
    def test_rotation_covariance(self):
        t=Task(145,67,15,7); w,i,k=ev(t)
        new=Task(-t.y,t.x,t.phi_deg+90,t.error_radius); z,j,q=ev(new)
        self.assertAlmostEqual(-w[1],z[0]); self.assertAlmostEqual(w[0],z[1]); self.assertEqual(k,q)
        for a,b in zip(i,j): self.assertAlmostEqual(a,b)
    def test_mid_path(self):
        for y in (-90,90): self.assertEqual(ev(Task(20,y))[2],R.INSIDE)
        self.assertEqual(ev(Task(20,0))[2],R.OUTSIDE)
    def test_constructed_forward(self):
        for q1 in range(-170,171,17):
            for q2 in range(13,168,11):
                a,b=map(math.radians,(q1,q1+q2))
                x,y=110*math.cos(a)+85*math.cos(b),110*math.sin(a)+85*math.sin(b)
                self.assertEqual(ev(Task(x,y,0,0),d=0)[2], R.INSIDE)
    def test_reject_invalid(self):
        for t in [Task(float('nan'),0),Task(5,float('inf')),Task(3,1,0,-1),Task(True,0)]:
            with self.assertRaises(ValueError): ev(t)
        with self.assertRaises(ValueError):ev(Task(10,0),L1=0)
if __name__=='__main__': unittest.main(verbosity=2)
