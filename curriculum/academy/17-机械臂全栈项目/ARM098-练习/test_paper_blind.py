from dataclasses import replace
from fractions import Fraction as Q
from itertools import product
import unittest
from paper_blind import CASES,SCENE,TARGET,Trace,measure,picture,review,trace_digest

class Review(unittest.TestCase):
    def test_named(self):
        a,b=CASES
        self.assertEqual(picture(a),picture(b))
        self.assertEqual(review(a.anonymous_id,picture(a),trace_digest(a)),("unknown",None))
        self.assertEqual(review(b.anonymous_id,picture(b),trace_digest(b)),("unknown",None))
        self.assertEqual(review(a.anonymous_id,picture(a),trace_digest(a),a),("pass",(Q(3),3)))
        self.assertEqual(review(b.anonymous_id,picture(b),trace_digest(b),b),("fail",(Q(1),4)))
    def test_binding(self):
        a,b=CASES
        for wrong in (b,replace(b,anonymous_id=a.anonymous_id),replace(a,scene="foreign"),
                      replace(a,rule="other"),replace(a,rows=((0,3),(2,3),(2,3),(8,3)))):
            self.assertEqual(review(a.anonymous_id,picture(a),trace_digest(a),wrong),("unknown",None))
        self.assertEqual(review(a.anonymous_id,(),trace_digest(a),a),("unknown",None))
    def test_lattice_oracle(self):
        # With integer knots, all linear breakpoints and the acceptance window
        # endpoints are integer. Filling every grid point gives an independent oracle.
        for knots in ((0,2,4,6,8),(0,1,5,7,8),(0,3,4,5,8)):
            for levels in product((0,1,Q(5,2),3,4),repeat=len(knots)):
                trace=Trace("paper",SCENE,tuple(zip(knots,levels)))
                filled={}
                for i in range(len(knots)-1):
                    a,b=knots[i:i+2]
                    z,w=levels[i:i+2]
                    scale=b-a
                    for t in range(a,b+1):
                        filled[t]=sum(([Q(z,scale)]*(b-t))+([Q(w,scale)]*(t-a)))
                grid=[(filled[x],x) for x in range(3,6)]
                z,t=sorted(grid)[0]
                self.assertEqual(measure(trace),(z,t))
                self.assertEqual(review("paper",picture(trace),trace_digest(trace),trace),
                                 ("pass" if all(v>=TARGET for v,x in grid) else "fail",(z,t)))
    def test_threshold_is_not_penetration(self):
        trace=Trace("edge",SCENE,((0,Q(9,4)),(8,Q(9,4))))
        self.assertEqual(review("edge",picture(trace),trace_digest(trace),trace),("fail",(Q(9,4),3)))
        self.assertGreater(measure(trace)[0],2)
