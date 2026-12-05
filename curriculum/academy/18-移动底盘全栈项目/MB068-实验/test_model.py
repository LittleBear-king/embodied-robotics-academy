from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import first,load,report


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def hull(vertices):
    pts=sorted(set(vertices))
    def chain(seq):
        acc=[]
        for p in seq:
            while len(acc)>1 and cross(acc[-2],acc[-1],p)<=0:
                acc.pop()
            acc.append(p)
        return acc[:-1]
    return chain(pts)+chain(pts[::-1])


def rectangle(lx,hx,ly,hy):
    return [(lx,ly),(hx,ly),(hx,hy),(lx,hy)]


def oracle(foot,obstacle,a,b):
    local=rectangle(*foot[0],*foot[1])
    swept=hull([(x+u,y+v) for x,y in (a,b) for u,v in local])
    other=rectangle(*obstacle[0],*obstacle[1])
    for poly in (swept,other):
        for p,q in zip(poly,poly[1:]+poly[:1]):
            axis=(q[1]-p[1],p[0]-q[0])
            r=[axis[0]*x+axis[1]*y for x,y in swept]
            s=[axis[0]*x+axis[1]*y for x,y in other]
            if max(r)<min(s) or max(s)<min(r):
                return False
    return True


class Audit(TestCase):
    def test_tail_example(self):
        c=load()
        f,o,p=c['foot'],c['obstacle'],c['direct']
        self.assertIsNone(first(f,o,p[0],p[0]))
        self.assertIsNone(first(f,o,p[1],p[1]))
        self.assertIsNone(first((('1/2','1/2'),(0,0)),o,*p))
        self.assertEqual(report(f,o,p),dict(state='closed_contact',L1=2,segment=0,parameter=F(1,4)))
        self.assertEqual(report(f,o,c['alternative']),dict(state='model_clear',L1=6))

    def test_independent_continuous_hull(self):
        f=((-2,F(1,2)),(F(-1,4),F(1,4)))
        ranges=tuple(map(F,('-1/2',0,'1/2',1,2,3)))
        for a,b,ob in product(product(ranges,repeat=2),product(ranges,repeat=2),
                              (((0,1),(0,1)),((1,F(3,2)),(2,3)))):
            self.assertEqual(first(f,ob,a,b) is not None,oracle(f,ob,a,b))

    def test_closed_time_border(self):
        f=((0,1),(0,1))
        o=((2,3),(0,1))
        self.assertEqual(first(f,o,(0,0),(1,0)),1)
        self.assertIsNone(first(f,o,(0,0),(F(1,2),0)))
        self.assertEqual(first(f,o,(1,0),(1,0)),0)
        self.assertIsNone(first(f,o,(0,0),(0,0)))
