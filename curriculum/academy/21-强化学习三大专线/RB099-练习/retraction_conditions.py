"""Paper claim impact tracing, never a rollback, delete, recall or control action."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

DEPS={'raw-timing':(), 'retained-ground':(), 'paper-identity':(),
      'timing-verdict':('raw-timing',),
      'ground-verdict':('retained-ground',),
      'paper-summary':('timing-verdict','ground-verdict','paper-identity')}
RANK={'clear':0,'note':1,'pause':2,'withdraw':3}

@dataclass(frozen=True)
class Signal:
    node: str
    kind: str
    supported: bool | None
    packet: str='paper-claim-v3'
    unit: str='paper-min-v1'
    received: int=12

def local(s):
    if s.kind=='confirmed-error':
        return 'withdraw' if s.supported is True else 'pause' if s.supported is None else 'clear'
    if s.kind=='material-change':
        return 'pause' if s.supported is not False else 'clear'
    return 'note' if s.supported is True else 'clear'

def review(signals, t=12):
    if type(t) is not int or t<0:
        raise ValueError('time')
    seeds=dict.fromkeys(DEPS,'clear')
    for s in signals:
        if (s.node not in DEPS or (s.packet,s.unit)!=('paper-claim-v3','paper-min-v1')
            or s.kind not in ('confirmed-error','material-change','presentation')
            or (s.supported is not None and type(s.supported) is not bool)
            or type(s.received) is not int or not 0<=s.received<=t):
            raise ValueError('signal-binding')
        seeds[s.node]=max((seeds[s.node],local(s)),key=RANK.get)
    state={}
    roots={}
    for k,parents in DEPS.items():
        inherited=[state[p] for p in parents if RANK[state[p]]>=RANK['pause']]
        state[k]=max((seeds[k],*inherited),key=RANK.get)
        is_seed=RANK[seeds[k]]>=RANK['pause']
        roots[k]=({k} if is_seed else set()).union(*(roots[p] for p in parents))
    return {'synthetic':True,'paper_state':state,'blocking_roots':{k:sorted(v) for k,v in roots.items()},
            'time_paper_min':t,'physical_state_observed':False,
            'release_authorized':False,'records_deleted':False}

def report():
    bad=Signal('raw-timing','confirmed-error',True)
    held=Signal('retained-ground','material-change',True)
    typo=Signal('paper-summary','presentation',True)
    return {'confirmed':review((bad,held)), 'pending':review((replace(bad,supported=None),)),
            'presentation':review((typo,)), 'no_signal':review(())}

class Tests(unittest.TestCase):
    def test_scope(self):
        r=report()['confirmed']
        self.assertEqual(r['paper_state']['timing-verdict'],'withdraw')
        self.assertEqual(r['paper_state']['ground-verdict'],'pause')
        self.assertEqual(r['paper_state']['paper-identity'],'clear')
        self.assertEqual(r['blocking_roots']['paper-summary'],['raw-timing','retained-ground'])
    def test_note_and_pending(self):
        r=report()
        self.assertEqual(r['presentation']['paper_state']['paper-summary'],'note')
        self.assertEqual(r['pending']['paper_state']['paper-summary'],'pause')
        self.assertEqual(r['no_signal']['paper_state']['paper-summary'],'clear')
    def test_independent_grid(self):
        ancestors={'raw-timing':{'raw-timing'},'retained-ground':{'retained-ground'},
                   'paper-identity':{'paper-identity'},'timing-verdict':{'raw-timing','timing-verdict'},
                   'ground-verdict':{'retained-ground','ground-verdict'},
                   'paper-summary':set(DEPS)}
        n=0
        for vector in product((False,None,True),repeat=len(DEPS)):
            x=dict(zip(DEPS,vector))
            r=review(tuple(Signal(k,'confirmed-error',v) for k,v in x.items()))
            for node,dep in ancestors.items():
                z={x[k] for k in dep}
                self.assertEqual(r['paper_state'][node],'withdraw' if True in z else 'pause' if None in z else 'clear')
            n+=1
        self.assertEqual(n,729)
    def test_bad_identity(self):
        a=Signal('raw-timing','confirmed-error',True)
        for s in (replace(a,packet='old'),replace(a,unit='seconds'),
                  replace(a,received=13),replace(a,node='other'),replace(a,supported=1)):
            with self.assertRaises(ValueError):
                review((s,))
    def test_no_auto_restore(self):
        a=Signal('raw-timing','confirmed-error',True)
        b=replace(a,supported=False)
        self.assertEqual(review((a,b)),review((b,a)))
        self.assertEqual(review((a,b))['paper_state']['paper-summary'],'withdraw')
    def test_scope_boundary(self):
        for c in report().values():
            self.assertFalse(c['records_deleted'])
            self.assertFalse(c['release_authorized'])
            self.assertFalse(c['physical_state_observed'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
