import itertools
import unittest
from fractions import Fraction as Q
from model import summarize

class Tests(unittest.TestCase):
    def test_cards(self):
        a=summarize(((1,4),(1,0),(1,4),(1,0)),'1/2')[1]
        b=summarize(((2,4),(2,0)),'1/2')[1]
        self.assertEqual((4,4,2,8,32,10,5),a)
        self.assertEqual((4,4,2,8,32,12,3),b)
        self.assertEqual((2,4,0,16,32,12,12),summarize(((1,4),(1,-4)),'1/2')[1])
    def test_independent_tick_ledger(self):
        n=0
        for rows,alpha in itertools.product(itertools.product(itertools.product((1,2),(-2,-1,0,2)),repeat=3),(Q(1,2),Q(2,3))):
            seq=[Q(i) for d,i in rows for _ in range(d)]
            trend=[Q(0)]
            for value in seq:
                trend.append(trend[-1]+(1-alpha)*(value**2-trend[-1]))
            expected=(len(seq),max(map(abs,seq)),sum(seq)/len(seq),sum(x*x for x in seq)/len(seq),sum(x*x for x in seq),max(trend),trend[-1])
            self.assertEqual(('paper_proxy_only',expected),summarize(rows,alpha))
            n+=1
        self.assertEqual(1024,n)
    def test_invariants(self):
        a=summarize(((2,3),(1,-1)),Q(1,3))[1]
        b=summarize(((1,3),(1,3),(1,-1)),Q(1,3))[1]
        c=summarize(((1,1),(2,-3)),Q(1,3))[1]
        self.assertEqual(a,b)
        self.assertEqual(a[0:2]+a[3:5],c[0:2]+c[3:5])
        self.assertEqual(a[2],-c[2])
    def test_gates(self):
        self.assertEqual(('uncovered',None),summarize(((1,None),),'1/2'))
        self.assertEqual(('uncovered',None),summarize(((1,1),),'1/2',False))
        self.assertEqual(('invalid_contract',None),summarize(((0,1),),'1/2'))
        self.assertEqual(('invalid_contract',None),summarize(((1,1),),1))
