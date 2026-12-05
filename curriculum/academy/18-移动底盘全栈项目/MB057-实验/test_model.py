from fractions import Fraction as F
from itertools import permutations,product
from unittest import TestCase
from model import Cache,correct,load


def ordered(initial,steps,events):
    m,p=map(F,initial)
    for t in range(len(steps)+1):
        precision,info=1/p,m/p
        for e in events:
            if e['t']==t:
                precision+=F(1,e['R'])
                info+=F(e['z'],e['R'])
        m,p=info/precision,1/precision
        if t<len(steps):
            u,q=steps[t]
            m,p=m+u,p+q
    return m,p


class Audit(TestCase):
    def test_hand_cases(self):
        c=load()
        f=Cache(c['initial'],2)
        for u,q in c['steps']:
            f.advance(u,q)
        self.assertEqual(correct(f.current(),c['late']),(1,F(3,4)))
        self.assertEqual(f.observe(c['late']),'accepted')
        self.assertEqual(f.current(),(4,F(5,2)))
        self.assertEqual(f.observe(c['mid']),'accepted')
        self.assertEqual(f.current(),(F(23,5),F(8,5)))

    def test_all_orders_against_information_oracle(self):
        for v,q in product((-1,0,1),(0,1)):
            steps=[(v,q),(2-v,1-q),(-v,q)]
            obs=[dict(id=str(i),t=t,z=z,R=r,era='A')
                 for i,(t,z,r) in enumerate(((0,1,2),(1,0,1),(1,3,2),(3,2,1)))]
            ref=ordered((0,1),steps,obs)
            for arrivals in permutations(obs):
                cache=Cache((0,1),3)
                for u,w in steps:
                    cache.advance(u,w)
                for e in arrivals:
                    self.assertEqual(cache.observe(e),'accepted')
                self.assertEqual(cache.current(),ref)

    def test_trim_and_contract(self):
        c=load()
        f=Cache(c['initial'],1)
        self.assertEqual(f.observe(c['late']),'accepted')
        for u,q in c['steps']:
            f.advance(u,q)
        self.assertEqual(f.start,1)
        self.assertEqual(f.observe(dict(c['late'],id='unseen')),'too_old')
        self.assertEqual(f.observe(dict(c['mid'],era='B')),'wrong_era')
        self.assertEqual(f.observe(dict(c['mid'],t=None)),'unknown_time')
        self.assertEqual(f.observe(dict(c['mid'],t=3)),'future')
        self.assertEqual(f.observe(c['late']),'duplicate')
        self.assertEqual(f.observe(dict(c['late'],z=3)),'identity_conflict')
        self.assertEqual(f.observe(c['mid']),'accepted')
        self.assertEqual(f.current(),ordered(c['initial'],c['steps'],[c['late'],c['mid']]))
        self.assertNotIn(0,f.events)
        self.assertNotIn(0,f.steps)
