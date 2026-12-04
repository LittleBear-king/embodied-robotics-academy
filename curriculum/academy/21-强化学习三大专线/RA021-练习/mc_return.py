"""Finite paper returns, no sampled hardware, environment, or training."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product

GAMMA=F(1,2)
PAPER_MODEL=((F(1,4),(4,)),(F(1,4),(0,0,0)),(F(1,2),(0,0,8)))
SLOTS=('paper-1','paper-2','paper-3','paper-4')

@dataclass(frozen=True)
class Episode:
    name: str
    rewards: tuple
    end: str
    unit: str='paper-point-v1'
    policy: str='paper-fixed-v2'

ROWS=(Episode('paper-1',(4,),'terminal'), Episode('paper-2',(0,0,8),'terminal'),
      Episode('paper-3',(0,0,8),'terminal'), Episode('paper-4',(0,0),'collector-cut'))

def direct(rewards,gamma):
    return sum((gamma**i*r for i,r in enumerate(rewards)), F(0))

def backward(rewards,gamma):
    v=F(0)
    for r in reversed(rewards):
        v=r+gamma*v
    return v

def audit(rows):
    index={r.name:r for r in rows}
    if len(index)!=len(rows) or index.keys()!=set(SLOTS):
        raise ValueError('episode-ledger')
    exact=[]
    possible=[]
    returns={}
    for name in SLOTS:
        r=index[name]
        if ((r.unit,r.policy)!=('paper-point-v1','paper-fixed-v2') or
            not isinstance(r.rewards,tuple) or not r.rewards or
            any(type(x) is not int for x in r.rewards) or
            r.end not in ('terminal','collector-cut')):
            raise ValueError('episode-contract')
        prefix=direct(r.rewards,GAMMA)
        if r.end=='terminal':
            if r.rewards not in tuple(v for _,v in PAPER_MODEL):
                raise ValueError('unbound-terminal')
            exact.append(prefix)
            lo=hi=prefix
            returns[name]=str(prefix)
        else:
            if r.rewards!=(0,0):
                raise ValueError('unbound-cut')
            lo,hi=prefix,prefix+GAMMA**len(r.rewards)*8
            returns[name]=None
        possible.append((lo,hi))
    return {'synthetic':True,'actual_training':False,'n_planned':len(SLOTS),'n_complete':len(exact),
            'episode_returns':returns,'conditional_complete_average':str(sum(exact)/len(exact)) if exact else None,
            'planned_mean_bound':[str(sum(x[i] for x in possible)/len(SLOTS)) for i in range(2)],
            'naive_zero_tail':str(sum(direct(r.rewards,GAMMA) for r in rows)/len(SLOTS)),
            'exact_model_expectation':str(sum(p*backward(v,GAMMA) for p,v in PAPER_MODEL))}

def report():
    return {'cut':audit(ROWS),
            'counterfactual_high':audit((*ROWS[:3],replace(ROWS[3],rewards=(0,0,8),end='terminal'))),
            'counterfactual_low':audit((*ROWS[:3],replace(ROWS[3],rewards=(0,0,0),end='terminal')))}

class Tests(unittest.TestCase):
    def test_exact_model(self):
        self.assertEqual(sum(p for p,_ in PAPER_MODEL),1)
        self.assertEqual(report()['cut']['exact_model_expectation'],'2')
    def test_cut(self):
        x=report()['cut']
        self.assertEqual(x['conditional_complete_average'],'8/3')
        self.assertIsNone(x['episode_returns']['paper-4'])
        self.assertEqual(x['planned_mean_bound'],['2','5/2'])
        self.assertEqual(x['naive_zero_tail'],'2')
    def test_counterfactuals(self):
        x=report()
        self.assertEqual(x['counterfactual_high']['planned_mean_bound'],['5/2','5/2'])
        self.assertEqual(x['counterfactual_low']['planned_mean_bound'],['2','2'])
    def test_independent_returns(self):
        n=0
        for size in range(1,5):
            for r,g in product(product((-1,0,2),repeat=size),(F(0),F(1,2),F(1))):
                self.assertEqual(direct(r,g),backward(r,g))
                n+=1
        self.assertEqual(n,360)
    def test_bad_ledger(self):
        for rows in (ROWS[:-1],ROWS+ROWS[:1],(replace(ROWS[0],policy='old'),*ROWS[1:]),
                     (replace(ROWS[0],unit='paper-mm'),*ROWS[1:]),
                     (*ROWS[:3],replace(ROWS[3],end='terminal'))):
            with self.assertRaises(ValueError):
                audit(rows)
    def test_scope_and_order(self):
        self.assertEqual(audit(ROWS),audit(ROWS[::-1]))
        self.assertFalse(audit(ROWS)['actual_training'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
