from fractions import Fraction as F
from itertools import product
import unittest
from audit import run,target,target_action,critics,ETA,TAU,GAMMA

def closed(t,d,post=True):
    start=list(range(d,t+1,d))
    offsets=[j if post else j-1 for j in start]
    actor=sum((ETA*(1-ETA)**(len(start)-i-1)*(1-F(1,2)**j)
              for i,j in enumerate(offsets)),F(0))
    tp=sum((TAU*(1-TAU)**(len(start)-i-1)*(1-F(1,2)**j)
           for i,j in enumerate(start)),F(0))
    actors=[sum((ETA*(1-ETA)**(i-k)*(1-F(1,2)**offsets[k])
                 for k in range(i+1)),F(0)) for i in range(len(start))]
    ta=sum((TAU*(1-TAU)**(len(start)-i-1)*a for i,a in enumerate(actors)),F(0))
    return actor,(tp,tp/2),ta

class Audit(unittest.TestCase):
    def test_closed_independent_schedule(self):
        for n,d,order in product(range(1,13),range(1,5),('pre','post')):
            for t,b,used,actor,tb,ta in run(n,d,order):
                a,ct,at=closed(t,d,order=='post')
                self.assertEqual((actor,tb,ta),(a,ct,at))
                self.assertEqual(used is not None,t%d==0)
                self.assertEqual(b,(1-F(1,2)**t,(1-F(1,2)**t)/2))
    def test_freeze_and_post_order(self):
        rows=run(6,2)
        for prev,row in zip(rows,rows[1:]):
            if row[0]%2:self.assertEqual(row[3:],prev[3:])
        self.assertEqual(rows[-1][3],F(105,128))
        self.assertNotEqual(rows[-1][3],run(6,2,'pre')[-1][3])
    def test_noise_order(self):
        vals=[target_action(F(9,10),z,F(1,4)) for z in (F(2,5),F(-2,5))]
        self.assertEqual(vals,[1,F(13,20)])
        self.assertEqual(sum(vals)/2,F(33,40))
        self.assertNotEqual(sum(vals)/2,F(9,10))
    def test_target_min_integral(self):
        states=(F(1),F(13,20))
        self.assertEqual([min(critics(a)) for a in states],[F(2),F(1769,800)])
        correct=sum(min(critics(a)) for a in states)/2
        wrong=min(sum(critics(a)[i] for a in states)/2 for i in (0,1))
        self.assertEqual(correct,F(3369,1600))
        self.assertEqual(wrong,F(1831,800))
        self.assertEqual(1+GAMMA*correct,F(46321,16000))
    def test_terminal_and_unknown(self):
        self.assertEqual(target(1,GAMMA,'terminal'),1)
        args=(F(9,10),F(2,5),F(1,4))
        self.assertEqual(target(1,GAMMA,'continuing',*args),F(14,5))
        self.assertEqual(target(1,GAMMA,'time_limit_with_final_state',*args),F(14,5))
        for kind in ('unknown','time_limit_with_final_state'):
            with self.assertRaises(ValueError):target(1,GAMMA,kind)
    def test_input_contract(self):
        for d in (0,-1,True,.5):
            with self.assertRaises(ValueError):run(3,d)
        with self.assertRaises(ValueError):
            target_action(F(3),F(0),F(1,4))
if __name__=='__main__':unittest.main()
