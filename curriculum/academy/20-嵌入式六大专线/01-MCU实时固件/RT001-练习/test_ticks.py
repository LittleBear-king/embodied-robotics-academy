import unittest
from ticks import elapsed,order,Range,age_verdict
class TickTests(unittest.TestCase):
 def test_all_small_oracle(self):
  for bits in (1,2,3,4):
   m=1<<bits
   for a in range(m):
    for b in range(m):
     for lo in range(0,2*m+1,2):
      for hi in range(lo,3*m+1,3):
       # Different oracle: march a hypothetical clock one tick at a time.
       clock=a; feasible=[]
       for t in range(hi+1):
        if t>=lo and clock==b: feasible.append(t)
        clock=0 if clock+1==m else clock+1
       exp=Range(feasible[0],feasible[-1],len(feasible)) if feasible else Range(None,None,0)
       actual=elapsed(bits,a,b,lo,hi,same_epoch=True)
       self.assertEqual(exp,actual)
       for threshold in (0,m//2,m):
        truth=["within" if t<=threshold else "late" for t in feasible]
        expected="inconsistent" if not truth else truth[0] if len(set(truth))==1 else "unknown"
        self.assertEqual(age_verdict(actual,threshold),expected)
 def test_half(self):
  self.assertEqual(order(8,250,122),"undefined-half")
  self.assertEqual(elapsed(8,250,122,128,128,same_epoch=True),Range(128,128,1))
 def test_reorder(self):
  self.assertEqual(order(8,250,238),"backward")
  self.assertEqual(elapsed(8,250,238,200,250,same_epoch=True),Range(244,244,1))
 def test_multiple_turns(self):
  self.assertEqual(elapsed(8,250,4,0,1000,same_epoch=True),Range(10,778,4))
 def test_epoch(self):
  with self.assertRaises(ValueError):elapsed(8,250,4,0,10,same_epoch=False)
 def test_invalid(self):
  for args in [(0,0,0,0,0),(2,-1,0,0,1),(2,0,4,0,1),(8,2,2,5,4),(True,0,0,0,0)]:
   with self.assertRaises(ValueError):elapsed(*args,same_epoch=True)
 def test_wide(self):
  self.assertEqual(elapsed(64,2**64-3,2,0,100,same_epoch=True),Range(5,5,1))
 def test_shift(self):
  for shift in range(256):
   self.assertEqual(elapsed(8,(250+shift)%256,(4+shift)%256,0,300,same_epoch=True),Range(10,266,2))
 def test_equal_not_duplicate(self):
  self.assertEqual(order(8,10,10),"equal-residue")
  self.assertEqual(age_verdict(elapsed(8,10,10,0,256,same_epoch=True),10),"unknown")
if __name__=="__main__": unittest.main()
