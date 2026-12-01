"""First-failure bracketing on synthetic immutable histories only."""
from math import ceil, log2
import sys
import unittest

P="pass"
F="fail"
U="unknown"

def bracket(read, size):
    if size<2: raise ValueError("need explicit endpoints")
    raw=[(0,read(0)),(size-1,read(size-1))]
    if (raw[0][1],raw[1][1])!=(P,F):
        return "invalid endpoints",None,tuple(raw)
    lo,hi=0,size-1
    while hi-lo>1:
        mid=(lo+hi)//2
        state=read(mid)
        raw.append((mid,state))
        if state==P: lo=mid
        elif state==F: hi=mid
        elif state==U: return "gap not certified",(lo,hi),tuple(raw)
        else: raise ValueError("unexpected state")
    return "adjacent only under monotonicity",(lo,hi),tuple(raw)

def audit(history):
    if len(history)<2 or any(x not in (P,F,U) for x in history):
        raise ValueError("ordered synthetic history required")
    seen_fail=False
    for state in history:
        if state==F: seen_fail=True
        if state==P and seen_fail: return "nonmonotonic, no single threshold"
    if U in history: return "incomplete, global transition unverified"
    edges=tuple(i for i in range(1,len(history)) if history[i-1]!=history[i])
    return ("complete transition",edges[0]) if len(edges)==1 else ("no transition",None)

class Tests(unittest.TestCase):
    def test_bracket_matches_independent_linear_truth(self):
        for length in range(2,39):
            for first in range(1,length):
                history=(P,)*first+(F,)*(length-first)
                state,interval,seen=bracket(history.__getitem__,length)
                self.assertEqual(interval,(first-1,first))
                self.assertEqual(audit(history),("complete transition",first))
                self.assertLessEqual(len(seen)-2,ceil(log2(length-1)))
    def test_nonmonotone_hides_earlier_failure(self):
        a=(P,F,P,P,P,F,F,F)
        state,interval,seen=bracket(a.__getitem__,len(a))
        self.assertEqual(interval,(4,5))
        self.assertNotIn(1,[i for i,_ in seen])
        self.assertEqual(audit(a),"nonmonotonic, no single threshold")
        self.assertEqual(a.index(F),1)
    def test_unknown_is_not_a_pass(self):
        a=(P,P,P,U,F,F,F,F)
        self.assertEqual(bracket(a.__getitem__,len(a))[:2],("gap not certified",(0,7)))
        self.assertEqual(audit(a),"incomplete, global transition unverified")
    def test_witnessed_reversal_beats_unknown(self):
        self.assertEqual(audit((P,F,U,P,F)),"nonmonotonic, no single threshold")
    def test_wrong_endpoint_not_a_search(self):
        self.assertEqual(bracket((F,F).__getitem__,2)[:2],("invalid endpoints",None))
        with self.assertRaises(ValueError): audit((P,"green"))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for a in ((P,P,P,P,P,F,F,F),(P,F,P,P,P,F,F,F),(P,P,P,U,F,F,F,F)):
            print(bracket(a.__getitem__,len(a)),audit(a))
        print("synthetic linear histories, no actual checkout or executions")
    else: sys.exit("use --test or no argument")
