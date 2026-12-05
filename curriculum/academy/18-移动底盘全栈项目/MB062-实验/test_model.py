from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import traverse,report,load


def oracle(size,a,b):
    if a==b:
        return []
    visits=[]
    for ij in product(*(range(n) for n in size)):
        lo,hi=F(0),F(1)
        for i,x,y in zip(ij,a,b):
            d=y-x
            if not d:
                if not i<=x<i+1:
                    break
            else:
                p,q=sorted((F(i-x,d),F(i+1-x,d)))
                lo,hi=max(lo,p),min(hi,q)
        else:
            if hi>lo:
                visits.append((lo,ij))
    return [g for _,g in sorted(visits)]


class Tests(TestCase):
    def test_examples(self):
        d=load()
        r={k:report(d['grid'],v) for k,v in d['beams'].items()}
        self.assertEqual(r['horizontal_hit']['path'],[(i,0) for i in range(4)])
        self.assertEqual(r['edge_hit']['path'],[(i,0) for i in range(3)])
        self.assertEqual(r['edge_hit']['occupied'],[(3,0)])
        self.assertEqual(r['horizontal_hit']['free'],r['edge_hit']['free'])
        self.assertEqual(r['diagonal_hit']['path'],[(0,0),(1,1),(2,2)])
        self.assertEqual(r['along_edge']['free'],[(i,1) for i in range(4)])
        self.assertEqual(r['returnless']['free'],[(i,0) for i in range(5)])
        self.assertEqual(r['invalid'],dict(state='unverified',free=[],occupied=[],unknown=20))

    def test_oracle_and_reverse(self):
        vals=tuple(map(F,('-1/2',0,'1/2',1,'3/2',2,3)))
        for a,b in product(product(vals,repeat=2),repeat=2):
            exp=oracle((3,2),a,b)
            self.assertEqual(traverse((3,2),a,b),exp)
            self.assertEqual(traverse((3,2),b,a),exp[::-1])

    def test_semantics(self):
        c=load()
        hit=c['beams']['horizontal_hit']
        for patch in ({'aligned':False},{'b':hit['a']},{'a':[-1,0]},{'b':[5,0]}):
            self.assertEqual(report(c['grid'],dict(hit,**patch))['state'],'unverified')
        h=report((2,2),dict(a=[0,0],b=['1/2','1/2'],kind='hit',aligned=True))
        self.assertEqual((h['free'],h['occupied'],h['unknown']),([] ,[(0,0)],3))
        boundary=report((2,2),dict(a=[0,0],b=[-1,0],kind='trusted_no_return',aligned=True))
        self.assertEqual((boundary['state'],boundary['free'],boundary['unknown']),('evidence',[],4))
