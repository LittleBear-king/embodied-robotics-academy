import itertools
import unittest
from model import counter_delta, report, timer

class TestClock(unittest.TestCase):
    def test_counter_examples(self):
        rs = report()["counter"]
        expected = {"single_wrap":(5,5,1,"unique"), "same_value":(0,0,1,"unique"),
                    "same_value_slow":(0,32,3,"ambiguous"), "ambiguous_wrap":(5,37,3,"ambiguous"),
                    "exclude_early":(21,21,1,"unique"), "bad_bound":(None,None,0,"inconsistent")}
        for k,want in expected.items():
            d = rs[k]
            self.assertEqual((d["least"],d["greatest"],d["candidates"],d["state"]),want)

    def test_counter_grid(self):
        n = 0
        for m in range(2,8):
            for a,b,l,u in itertools.product(range(m),range(m),range(10),range(10)):
                if l > u:
                    continue
                proof = [d for d in range(l,u+1) if (a+d)%m == b]
                x = counter_delta(m,a,b,l,u)
                self.assertEqual(x["candidates"],len(proof))
                self.assertEqual(x["least"],min(proof,default=None))
                self.assertEqual(x["greatest"],max(proof,default=None))
                n += 1
        self.assertEqual(n,7645)

    def test_timer_examples(self):
        cases = report()["timer"]
        self.assertEqual(cases["periodic"]["background_grid_points"],2)
        self.assertEqual(cases["suppressed"]["background_grid_points"],0)
        for k,vals in (("periodic",(1,2,3,6)),("suppressed",(0,3,3,6)),
                       ("phase_aligned",(0,3,3,6)),("boundary",(0,0,0,0)),
                       ("shifted",(3,3,2,8))):
            x=cases[k]
            self.assertEqual(tuple(x[f] for f in ("eligibility_slip","dispatch_slip","service","e2e_lateness")),vals)

    def test_timer_grid(self):
        n = 0
        for p in range(1,7):
            for phase,s,d,lag,svc,mode in itertools.product(range(p),range(5),range(6),range(3),range(3),(False,True)):
                end = s+d
                actual_grid = [x for x in range(phase,end+p+lag+1,p)]
                desired = min(x for x in actual_grid if x>=end)
                k = end if mode else desired
                x = timer(p,phase,s,d,k+lag,k+lag+svc,mode)
                self.assertEqual(x["periodic_eligible"],desired)
                self.assertEqual(x["selected"],k)
                self.assertEqual(x["background_grid_points"],0 if mode else sum(s<=t<=k+lag for t in actual_grid))
                self.assertEqual(x["eligibility_slip"]+x["dispatch_slip"]+x["service"],x["e2e_lateness"])
                n += 1
        self.assertEqual(n,11340)

    def test_invalid(self):
        for args in [(1,0,0,0,0),(16,16,3,0,9),(16,0,3,5,2),(16,True,3,0,9)]:
            with self.assertRaisesRegex(ValueError,"counter"):
                counter_delta(*args)
        for args in [(0,0,0,0,0,0,False),(4,4,0,0,0,0,False),(4,0,0,0,0,0,0)]:
            with self.assertRaisesRegex(ValueError,"timer"):
                timer(*args)
        for dispatch,finish in [(7,10),(9,8)]:
            with self.assertRaisesRegex(ValueError,"endpoint order"):
                timer(4,0,1,6,dispatch,finish,False)

    def test_whole_period_translation(self):
        a = timer(4,3,1,6,10,13,False)
        b = timer(4,3,9,6,18,21,False)
        for key in ("deadline","periodic_eligible","selected","dispatch","finish"):
            self.assertEqual(b[key]-a[key],8)
        for key in ("eligibility_slip","dispatch_slip","service","e2e_lateness","background_grid_points"):
            self.assertEqual(b[key],a[key])

if __name__ == "__main__":
    unittest.main()
