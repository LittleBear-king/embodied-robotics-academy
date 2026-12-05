import itertools
import unittest
from model import compare

def rec(m,c,seq=0):
    return ('src','boot','generation','version',m,'interval',seq,c)

class Tests(unittest.TestCase):
    def test_independent_scan(self):
        n=0
        for m in range(2,9):
            for a,b,(lo,hi) in itertools.product(range(m),range(m),((-1,1),(-8,8),(0,9),(-9,-1),(3,7),(8,8),(-2,2))):
                candidates=[d for d in range(lo,hi+1) if divmod(a+d,m)[1]==b]
                status,vals=compare(rec(m,a),rec(m,b,1),(lo,hi))
                want='unique_within_bound' if len(candidates)==1 else 'ambiguous' if candidates else 'no_candidate'
                self.assertEqual(want,status)
                self.assertEqual((len(candidates),candidates[0] if len(candidates)==1 else None),vals[1:])
                n+=1
        self.assertEqual(1421,n)
    def test_direction_and_ties(self):
        a,b=rec(256,250),rec(256,3,1)
        self.assertEqual(('unique_within_bound',(9,1,9)),compare(a,b,(-20,20)))
        self.assertEqual(('unique_within_bound',(247,1,-9)),compare(rec(256,3),rec(256,250,1),(-20,20)))
        self.assertEqual(('ambiguous',(9,2,None)),compare(a,b,(0,300)))
        self.assertEqual(('ambiguous',(128,2,None)),compare(rec(256,0),rec(256,128,1),(-128,128)))
        self.assertEqual(('unique_within_bound',(128,1,128)),compare(rec(256,0),rec(256,128,1),(0,128)))
        self.assertEqual(('unique_within_bound',(9,1,265)),compare(a,b,(260,270)))
    def test_identity_first(self):
        old=rec(256,250)
        for idx,label in ((0,'different_stream'),(1,'different_boot'),(2,'counter_reinitialized'),(3,'incomparable_definition'),(5,'incomparable_definition')):
            new=list(rec(256,3,1))
            new[idx]='other'
            self.assertEqual((label,None),compare(old,new,(-20,20)))
        self.assertEqual(('uncovered',None),compare(old,rec(256,3,1),(-20,20),False))
    def test_order_and_bounds(self):
        a=rec(256,250,3)
        self.assertEqual(('duplicate',None),compare(a,a,(-20,20)))
        self.assertEqual(('sequence_conflict',None),compare(a,rec(256,3,3),(-20,20)))
        self.assertEqual(('out_of_order',None),compare(a,rec(256,3,2),(-20,20)))
        self.assertEqual(('missing_bound',None),compare(a,rec(256,3,4),None))
        self.assertEqual(('no_candidate',(9,0,None)),compare(a,rec(256,3,4),(-2,2)))
