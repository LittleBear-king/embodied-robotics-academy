"""Paper witness audit, not an interlock or a safe-output implementation."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

SOURCES={'input':'paper-input','decision':'paper-logic','submitted':'paper-host',
         'ack':'paper-receiver','effect':'paper-independent'}
CHAIN=tuple(SOURCES)

@dataclass(frozen=True)
class Note:
    stage: str
    source: str
    low: int
    high: int
    state: str
    run: str='paper-run-v2'
    subject: str='paper-unit-A'
    event: str='paper-case-4'
    clock: str='paper-ms-v1'

BASE=(Note('input','paper-input',0,1,'trigger'),
      Note('decision','paper-logic',3,3,'block'),
      Note('submitted','paper-host',4,4,'recorded'),
      Note('ack','paper-receiver',5,5,'received'))
FAST=Note('effect','paper-independent',6,7,'paper-effect')
AMBIG=replace(FAST,low=7,high=9)
LATE=replace(FAST,low=10,high=11)
STATES={'input':{'trigger'},'decision':{'block'},'submitted':{'recorded'},
        'ack':{'received'},'effect':{'paper-effect','paper-conflict'}}

def matchtime(a,b,c,d,budget):
    lo,hi=c-b,d-a
    return ('within' if hi<=budget else 'late' if lo>budget else 'uncertain'),(lo,hi)

def audit(notes):
    seen={r.stage:r for r in notes}
    if len(seen)!=len(notes) or not seen.keys()<=set(CHAIN):
        raise ValueError('stage')
    for k,r in seen.items():
        if ((r.run,r.subject,r.event,r.clock)!=('paper-run-v2','paper-unit-A','paper-case-4','paper-ms-v1')
            or r.source!=SOURCES[k] or r.state not in STATES[k]
            or type(r.low) is not int or type(r.high) is not int or not 0<=r.low<=r.high):
            raise ValueError('witness-binding')
    ordered=[seen[k] for k in CHAIN if k in seen]
    if any(a.high>b.low for a,b in zip(ordered,ordered[1:])):
        raise ValueError('interval-order-unproven')
    holes=[k for k in CHAIN if k not in seen]
    prefix=next((i for i,k in enumerate(CHAIN) if k not in seen),len(CHAIN))
    if holes:
        result,bound='evidence-incomplete',None
    elif seen['effect'].state=='paper-conflict':
        result,bound='paper-effect-conflict',None
    else:
        a,e=seen['input'],seen['effect']
        result,bound=matchtime(a.low,a.high,e.low,e.high,8)
    return {'synthetic':True,'paper_status':result,'holes':holes,'prefix_length':prefix,
            'paper_latency_ms':bound,'actual_interlock_validated':False,
            'physical_work_authorized':False}

def report():
    return {'fast':audit(BASE+(FAST,)),'late':audit(BASE+(LATE,)),'overlap':audit(BASE+(AMBIG,)),
            'ack-only':audit(BASE), 'missing-decision':audit((BASE[0],*BASE[2:],FAST)),
            'conflicting-effect':audit(BASE+(replace(FAST,state='paper-conflict'),))}

class Tests(unittest.TestCase):
    def test_outcomes(self):
        r=report()
        self.assertEqual((r['fast']['paper_status'],r['fast']['paper_latency_ms']),('within',(5,7)))
        self.assertEqual((r['late']['paper_status'],r['late']['paper_latency_ms']),('late',(9,11)))
        self.assertEqual((r['overlap']['paper_status'],r['overlap']['paper_latency_ms']),('uncertain',(6,9)))
        self.assertEqual(r['conflicting-effect']['paper_status'],'paper-effect-conflict')
    def test_ack_and_missing(self):
        r=report()
        self.assertEqual((r['ack-only']['prefix_length'],r['ack-only']['holes']),(4,['effect']))
        self.assertEqual(r['missing-decision']['prefix_length'],1)
        self.assertIsNone(r['missing-decision']['paper_latency_ms'])
    def test_independent_grid(self):
        n=0
        for a,b,c,d,D in product(range(5),range(5),range(5),range(5),range(6)):
            if not a<=b<=c<=d:
                continue
            possible={end-start for start in range(a,b+1) for end in range(c,d+1)}
            label='within' if max(possible)<=D else 'late' if min(possible)>D else 'uncertain'
            self.assertEqual(matchtime(a,b,c,d,D),(label,(min(possible),max(possible))))
            n+=1
        self.assertEqual(n,420)
    def test_wrong_witness(self):
        for f in (replace(FAST,source='paper-host'),replace(FAST,event='wrong'),
                  replace(FAST,run='old'),replace(FAST,clock='paper-sec'),
                  replace(FAST,subject='paper-unit-B')):
            with self.assertRaises(ValueError):
                audit(BASE+(f,))
    def test_order(self):
        self.assertEqual(audit(BASE+(FAST,)),audit((FAST,*BASE[::-1])))
        with self.assertRaisesRegex(ValueError,'interval-order'):
            audit(BASE+(replace(FAST,low=4),))
    def test_no_permission(self):
        for v in report().values():
            self.assertFalse(v['actual_interlock_validated'])
            self.assertFalse(v['physical_work_authorized'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
