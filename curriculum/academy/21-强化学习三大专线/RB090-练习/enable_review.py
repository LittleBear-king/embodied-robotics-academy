"""Paper progression; outputs are not device permissions."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

GROUPS = (('identity',('081','082','083')),
          ('decision',('084','085','086')),
          ('replay',('087','088','089')))
KEYS = tuple(x for _,cards in GROUPS for x in cards)

@dataclass(frozen=True)
class Card:
    lesson: str
    verdict: str = 'pass'
    candidate: str = 'packet-v2'
    stage: str = 'synthetic-only'

BASE = tuple(Card(k) for k in KEYS)

def review(cards):
    actual={c.lesson:c for c in cards}
    if (len(actual)!=len(cards) or not actual.keys()<=set(KEYS)
        or any(c.stage!='synthetic-only' or c.candidate!='packet-v2'
               or c.verdict not in ('pass','fail','unknown') for c in cards)):
        raise ValueError('packet-binding')
    results={}
    upstream=True
    prefix=0
    for name, keys in GROUPS:
        marks=[actual[k].verdict if k in actual else 'unknown' for k in keys]
        local = 'fail' if 'fail' in marks else 'pass' if set(marks)=={'pass'} else 'unknown'
        reachable = upstream and local=='pass'
        prefix += int(reachable)
        results[name] = {'local':local, 'paper_reached':reachable,
                         'upstream_complete':upstream}
        upstream=reachable
    return {'synthetic':True,'layers':results,'paper_prefix':prefix,
            'physical_authorized':False,'hardware_validated':False}

def report():
    return {'full':review(BASE),'hole':review(BASE[:2]+BASE[3:]),
            'failed':review((*BASE[:5],replace(BASE[5],verdict='fail'),*BASE[6:])),
            'empty':review(())}

class Tests(unittest.TestCase):
    def test_full(self):
        x=report()['full']
        self.assertEqual(x['paper_prefix'],3)
        self.assertFalse(x['physical_authorized'])
        self.assertFalse(x['hardware_validated'])
    def test_hole(self):
        x=report()['hole']
        self.assertEqual(x['paper_prefix'],0)
        self.assertEqual(x['layers']['replay']['local'],'pass')
        self.assertFalse(x['layers']['replay']['paper_reached'])
    def test_failure(self):
        x=report()['failed']
        self.assertEqual(x['paper_prefix'],1)
        self.assertEqual(x['layers']['decision']['local'],'fail')
    def test_binding(self):
        for rows in (BASE+BASE[:1],(replace(BASE[0],candidate='v1'),),
                     (replace(BASE[0],lesson='090'),),(replace(BASE[0],stage='hardware'),),
                     (replace(BASE[0],verdict='good'),)):
            with self.assertRaises(ValueError):
                review(rows)
    def test_independent_prefix(self):
        n=0
        for raw in product(('pass','fail','unknown'),repeat=9):
            ok={i for i,v in enumerate(raw,1) if v=='pass'}
            edges=set(range(1,10))-ok
            first_bad=min(edges,default=10)
            expected=(first_bad-1)//3
            rows=tuple(replace(c,verdict=v) for c,v in zip(BASE,raw))
            self.assertEqual(review(rows)['paper_prefix'],expected)
            n+=1
        self.assertEqual(n,19683)
    def test_reordered(self):
        self.assertEqual(review(BASE),review(BASE[::-1]))
        self.assertEqual(report()['empty']['paper_prefix'],0)

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
