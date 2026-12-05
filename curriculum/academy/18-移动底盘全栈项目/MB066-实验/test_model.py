from fractions import Fraction as F
from itertools import product
from unittest import TestCase
from model import search,load


def enumerate_routes(nodes,edges,s,g,d,w):
    routes=[]
    def recur(p,length):
        if p[-1]==g:
            penalty=sum(d-nodes[t] for t in p[1:] if nodes[t]<d)
            routes.append((length+w*penalty,p,length,penalty))
        else:
            for a,b,l in edges:
                if a==p[-1] and b not in p:
                    recur(p+(b,),length+l)
    recur((s,),0)
    return min(routes) if routes else None


class Audit(TestCase):
    def test_equal_length_and_switch(self):
        c=load()
        n,e=c['nodes'],c['edges']
        r=[search(n,e,'s','g',4,w) for w in (0,1,2,F(5,2))]
        self.assertEqual([x['path'] for x in r],[('s','a','b','g'),('s','c','d','g'),('s','c','d','g'),('s','e','g')])
        self.assertEqual([x['cost'] for x in r],[6,7,8,8])
        self.assertEqual((r[0]['length'],r[1]['length'],r[0]['bottleneck'],r[1]['bottleneck']),(6,6,1,3))

    def test_independent_simple_routes_oracle(self):
        c=load()
        n,e=c['nodes'],c['edges']+[('a','s',1),('b','d',1),('d','c',3)]
        choices=(('s','a'),('s','c'),('s','e'),('d','g'),('b','d'),('e','g'))
        for mask,w,d in product(product((False,True),repeat=len(choices)),(0,F(1,3),1,2,4),(2,4)):
            removed={k for k,yes in zip(choices,mask) if yes}
            es=[row for row in e if tuple(row[:2]) not in removed]
            ref=enumerate_routes(n,es,'s','g',d,w)
            out=search(n,es,'s','g',d,w)
            if ref is None:
                self.assertEqual(out,{'state':'unreachable'})
            else:
                self.assertEqual(tuple(out[k] for k in ('cost','path','length','penalty')),ref)

    def test_scope(self):
        self.assertEqual(search({'a':0},[],'a','a',4,1)['cost'],0)
        self.assertEqual(search({'a':0,'b':0},[],'a','b',4,1),{'state':'unreachable'})
        with self.assertRaises(ValueError):
            search({'a':0,'b':0},[('a','b',-1)],'a','b',4,1)
