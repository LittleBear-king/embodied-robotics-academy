from itertools import product
from unittest import TestCase
from model import astar,load


def exhaustive(edges,s,t):
    totals=[]
    def paths(u,cost,seen):
        if u==t:
            totals.append(cost)
        else:
            for a,b,w in edges:
                if a==u and b not in seen:
                    paths(b,cost+w,seen|{b})
    paths(s,0,{s})
    return min(totals) if totals else None


class Audit(TestCase):
    def test_frozen(self):
        c=load()
        z,a,o=[astar(c['edges'],c['heuristics'][k],'s','t') for k in ('zero','admissible','overestimate')]
        self.assertEqual([v['cost'] for v in (z,a,o)],[4,4,8])
        self.assertEqual(z['expanded'],['s','b','c','a','d','t'])
        self.assertEqual(a['expanded'],['s','a','t'])
        self.assertEqual(o['expanded'],['s','b','t'])
        self.assertEqual(exhaustive(c['edges'],'s','t'),4)

    def test_reopen_needed(self):
        e=[('s','a',3),('s','b',1),('b','a',1),('a','t',3)]
        h={'s':0,'a':0,'b':3,'t':0}
        self.assertTrue(all(h[u]<=exhaustive(e,u,'t') for u in h))
        self.assertGreater(h['b'],1+h['a'])
        r=astar(e,h,'s','t')
        self.assertEqual((r['cost'],r['expanded']), (5,['s','a','b','a','t']))
        self.assertEqual(astar(e,h,'s','t',reopen=False)['cost'],6)

    def test_many_finite_graphs(self):
        c=load()
        edges=c['edges']+[('b','a',1),('a','c',2)]
        nodes=c['heuristics']['zero']
        for bits in product((0,1),repeat=8):
            es=[e for i,e in enumerate(edges) if i>=len(bits) or bits[i]]
            truth={u:exhaustive(es,u,'t') for u in nodes}
            for subset in ((),('a','b','c'),tuple(nodes)):
                h={u:(truth[u] or 0) if u in subset else 0 for u in nodes}
                out=astar(es,h,'s','t')
                self.assertEqual(out.get('cost'),truth['s'])
                if truth['s'] is None:
                    self.assertEqual(out['state'],'unreachable')
                else:
                    trail=out['route']
                    self.assertEqual(sum(next(w for a,b,w in es if (a,b)==(u,v))
                                         for u,v in zip(trail,trail[1:])),truth['s'])
        self.assertEqual(astar([],{'t':0},'t','t')['cost'],0)
