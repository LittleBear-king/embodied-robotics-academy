"""Paper start readiness and final recheck: not a device authorization."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

SOURCES = {'pose':'pose-checker','health':'health-checker','slot':'resource-checker'}

@dataclass(frozen=True)
class Witness:
    name: str
    source: str
    issue: int
    until: int
    value: bool | None = True
    epoch: str = 'session-v2'
    unit: str = 'paper-ms-v1'

@dataclass(frozen=True)
class Intent:
    ident: str = 'request-A'
    issue: int = 10
    until: int = 17
    epoch: str = 'session-v2'
    unit: str = 'paper-ms-v1'

@dataclass(frozen=True)
class Snapshot:
    t: int
    epoch: str
    locked: bool
    witnesses: tuple
    unit: str = 'paper-ms-v1'

BASE = Snapshot(10,'session-v2',False,tuple(
    Witness(n,s,a,b) for (n,s),(a,b) in zip(SOURCES.items(),((7,13),(8,16),(9,15)))))
REQ = Intent()

def valid_times(a,b):
    return type(a) is int and type(b) is int and 0 <= a <= b

def check(s, req):
    if s.unit != 'paper-ms-v1' or type(s.t) is not int or s.t < 0 or type(s.locked) is not bool:
        raise ValueError('snapshot')
    if s.locked:
        return 'locked'
    if req is None:
        return 'no-intent'
    if (req.epoch != s.epoch or req.unit != s.unit or not req.ident
        or not valid_times(req.issue, req.until)):
        return 'intent-unbound'
    if not req.issue <= s.t <= req.until:
        return 'intent-outside'
    w = {r.name:r for r in s.witnesses}
    if len(w) != len(s.witnesses) or not set(w) <= set(SOURCES):
        return 'witness-unbound'
    for r in w.values():
        if (r.epoch != s.epoch or r.unit != s.unit or r.source != SOURCES[r.name]
            or not valid_times(r.issue,r.until)
            or r.value is not None and type(r.value) is not bool):
            return 'witness-unbound'
    fresh = [r for r in w.values() if r.issue <= s.t <= r.until]
    if any(r.value is False for r in fresh):
        return 'known-block'
    if len(fresh) != len(SOURCES) or any(r.value is None for r in fresh):
        return 'evidence-unknown'
    return 'paper-ready'

def run(first, last, req=REQ, used=frozenset()):
    if last.t < first.t:
        raise ValueError('order')
    a = check(first,req)
    b = check(last,req)
    if a != 'paper-ready':
        outcome = 'no-precheck'
    elif b != 'paper-ready':
        outcome = 'no-final-check'
    elif req.ident in used:
        outcome = 'duplicate-consumption'
    else:
        outcome = 'paper-token-only'
    return [a,b,outcome]

def report():
    return {'synthetic':True,'machine_start_observed':False,'cases':{
        'at-close':run(BASE,replace(BASE,t=13)),
        'past-close':run(BASE,replace(BASE,t=14)),
        'lock-between':run(BASE,replace(BASE,t=12,locked=True)),
        'reused':run(BASE,replace(BASE,t=12),used={'request-A'}),
        'restart':run(BASE,replace(BASE,t=11,epoch='session-v3')),
        'no-intent':run(BASE,replace(BASE,t=11),None),
    }}

class Tests(unittest.TestCase):
    def test_demo(self):
        c = report()['cases']
        self.assertEqual(c['at-close'],['paper-ready','paper-ready','paper-token-only'])
        self.assertEqual(c['past-close'],['paper-ready','evidence-unknown','no-final-check'])
        self.assertEqual(c['lock-between'],['paper-ready','locked','no-final-check'])
        self.assertEqual(c['reused'][-1],'duplicate-consumption')
        self.assertEqual(c['restart'][1],'intent-unbound')
        self.assertEqual(c['no-intent'][-1],'no-precheck')
    def test_invalid_witness(self):
        w = BASE.witnesses
        for other in (w+(w[0],), (replace(w[0],source='wrong'),*w[1:]),
                      (replace(w[0],epoch='old'),*w[1:]), (replace(w[0],unit='s'),*w[1:]),
                      (replace(w[0],issue=99),*w[1:])):
            self.assertEqual(check(replace(BASE,witnesses=other),REQ),'witness-unbound')
    def test_unknown_and_false(self):
        w = BASE.witnesses
        for other in (w[:2],(replace(w[0],value=None),*w[1:]),(replace(w[0],issue=11),*w[1:])):
            self.assertEqual(check(replace(BASE,witnesses=other),REQ),'evidence-unknown')
        negative = replace(w[0],value=False)
        self.assertEqual(check(replace(BASE,witnesses=(negative,)),REQ),'known-block')
        self.assertEqual(check(replace(BASE,t=14,witnesses=(negative,*w[1:])),REQ),'evidence-unknown')
    def test_grid(self):
        n = 0
        for t, a, b, c in product(range(7),range(5),range(5),range(5)):
            w = tuple(replace(wi,issue=j,until=j+2) for wi,j in zip(BASE.witnesses,(a,b,c)))
            allowed = set(range(a,a+3)) & set(range(b,b+3)) & set(range(c,c+3)) & set((1,2,3,4))
            out = check(replace(BASE,t=t,witnesses=w),replace(REQ,issue=1,until=4))
            self.assertEqual(out=='paper-ready',t in allowed)
            n += 1
        self.assertEqual(n,875)
    def test_identity_input(self):
        self.assertEqual(check(BASE,replace(REQ,epoch='old')),'intent-unbound')
        self.assertEqual(check(BASE,replace(REQ,issue=11)),'intent-outside')
        with self.assertRaisesRegex(ValueError,'order'):
            run(BASE,replace(BASE,t=8))
    def test_not_hardware(self):
        self.assertFalse(report()['machine_start_observed'])
        self.assertEqual(check(BASE,REQ),check(replace(BASE,witnesses=BASE.witnesses[::-1]),REQ))

if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'report':
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
