from copy import deepcopy
from fractions import Fraction as F
from itertools import product
import unittest
from audit import BASE,action,compare,digest,report,td_target,transition


class Verify(unittest.TestCase):
    def test_constant_control_independent_triangle_formula(self):
        n=0
        for h,rep,k,u in product((F(1,5),F(1,10),F(1,20)),(1,2,4),range(1,7),range(-2,3)):
            total=rep*k
            self.assertEqual(transition(h,rep,[u]*k),
                             (total*h,total*h*u,h*h*u*F(total*(total-1),2)))
            n+=1
        self.assertEqual(n,270)

    def test_varying_controls_by_position_integral(self):
        for up,down in product(range(-3,4),repeat=2):
            h=F(1,5)
            a,b=3*h,3*h
            exact=(F(up)*a*a/2+F(up)*a*b+F(down)*b*b/2)
            bias=h*(up*a+down*b)/2
            self.assertEqual(transition(h,3,[up,down]),(a+b,up*a+down*b,exact-bias))

    def test_wrapper_order_distinguishes_same_action_normalization(self):
        first=(("scale",2),("clip",1))
        second=first[::-1]
        expected_a=("-1","-1","-1","-1/2","0","1/2","1","1","1")
        expected_b=("-2","-3/2","-1","-1/2","0","1/2","1","3/2","2")
        for i in range(-4,5):
            a=F(i,4)
            j=i+4
            self.assertEqual(str(action(a,first)),expected_a[j])
            self.assertEqual(str(action(a,second)),expected_b[j])

    def test_bootstrap_independent_lookup(self):
        states={(False,False):F(23,5),(True,False):F(1),(False,True):F(23,5),(True,True):F(1)}
        for flags,wanted in states.items():
            self.assertEqual(td_target(1,F(9,10),4,*flags),wanted)

    def test_contract_digest_semantics(self):
        reversed_mapping=dict(reversed(tuple(BASE.items())))
        self.assertEqual(digest(reversed_mapping),digest(BASE))
        self.assertEqual(compare(BASE,reversed_mapping),("same-declared-fields",()))
        for item in ("runtime","model","action","observation","episode","timing","reward"):
            incomplete=deepcopy(BASE)
            del incomplete[item]
            self.assertEqual(compare(BASE,incomplete),("unknown-incomplete",()))
            with self.assertRaises(ValueError):
                digest(incomplete)
        changed=deepcopy(BASE)
        changed["action"]["wrappers"].reverse()
        self.assertNotEqual(digest(changed),digest(BASE))
        self.assertEqual(compare(BASE,changed),("identity-diff",("action",)))

    def test_report_and_invalid(self):
        d=report()
        self.assertEqual(d["position_time_rewards"],{
            "base_5_commands":["1","1","9/20"],
            "fast_5_commands":["1/2","1/2","9/80"],
            "fast_matched_second":["1","1","19/40"]})
        self.assertEqual(d["wrapper_orders"],["1","3/2"])
        self.assertEqual(d["same_shape_different_policy_input"],["-3","0"])
        self.assertEqual(d["td_target_terminal_censored_legacy"],["1","23/5","1"])
        for fn,args in ((td_target,(1,2,4,False,True)),
                        (td_target,(1,1,4,1,False)),
                        (transition,(0,1,[1])),(transition,(1,0,[1])),
                        (action,(1,[("clip",0)]))):
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
