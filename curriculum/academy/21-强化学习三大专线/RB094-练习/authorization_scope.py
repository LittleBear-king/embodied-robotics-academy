"""Paper-only scope matching: no credentials, device or authorization issuance."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Scope:
    actor: str = 'paper-reviewer'
    object_id: str = 'paper-unit-A'
    action: str = 'compare-synthetic-card'
    stage: str = 'offline'
    scene: str = 'paper-room'
    version: str = 'paper-v3'
    purpose: str = 'paper-scope-review'

@dataclass(frozen=True)
class Approval:
    scope: Scope = Scope()
    authority: str = 'paper-issuer-v1'
    issued: int = 10
    until: int = 15
    unit: str = 'paper-min-v1'
    revoked: int | None = None
    verified: bool | None = True

@dataclass(frozen=True)
class Request:
    scope: Scope = Scope()
    earliest: int = 13
    latest: int = 13
    unit: str = 'paper-min-v1'
    safety_evidence: bool | None = True

KEYS=('actor','object_id','action','stage','scene','version','purpose')

def classify(a,r):
    if not (type(r.earliest) is int and type(r.latest) is int
            and 0<=r.earliest<=r.latest and r.unit=='paper-min-v1'
            and (r.safety_evidence is None or type(r.safety_evidence) is bool)):
        raise ValueError('request-schema')
    if a is None:
        return 'approval-missing'
    if not (type(a.issued) is int and type(a.until) is int and 0<=a.issued<a.until
            and a.unit==r.unit and (a.verified is None or type(a.verified) is bool)
            and (a.revoked is None or type(a.revoked) is int and a.revoked>=a.issued)):
        raise ValueError('approval-schema')
    if a.authority!='paper-issuer-v1' or a.verified is not True:
        return 'authority-unverified'
    if a.scope!=r.scope or r.scope!=Scope():
        return 'outside-paper-scope'
    end=min(a.until,a.revoked) if a.revoked is not None else a.until
    if end<=a.issued or r.latest<a.issued or r.earliest>=end:
        return 'revoked-or-outside-window'
    if not a.issued<=r.earliest<=r.latest<end:
        return 'time-uncertain'
    if r.safety_evidence is not True:
        return 'context-block' if r.safety_evidence is False else 'context-unknown'
    return 'paper-match-only'

def report():
    a,r=Approval(),Request()
    return {'synthetic':True,'physical_work_authorized':False,'actual_activity_observed':False,
            'cases':{'base':classify(a,r),'expired':classify(a,replace(r,earliest=15,latest=15)),
                     'straddle':classify(a,replace(r,earliest=14,latest=15)),
                     'withdrawn':classify(replace(a,revoked=13),r),
                     'unknown_context':classify(a,replace(r,safety_evidence=None)),
                     'object_change':classify(a,replace(r,scope=replace(r.scope,object_id='paper-unit-B'))),
                     'missing':classify(None,r),'unverified':classify(replace(a,verified=None),r)}}

class Tests(unittest.TestCase):
    def test_report(self):
        c=report()['cases']
        self.assertEqual(c['base'],'paper-match-only')
        self.assertEqual(c['expired'],'revoked-or-outside-window')
        self.assertEqual(c['straddle'],'time-uncertain')
        self.assertEqual(c['withdrawn'],'revoked-or-outside-window')
    def test_dimensions(self):
        for k in KEYS:
            a,r=Approval(),Request()
            z=replace(r.scope,**{k:'other'})
            self.assertEqual(classify(a,replace(r,scope=z)),'outside-paper-scope')
            self.assertEqual(classify(replace(a,scope=z),replace(r,scope=z)),'outside-paper-scope')
    def test_independent_time(self):
        n=0
        for a,b,x,y,c in product(range(4),range(4),range(4),range(4),(None,0,1,2,3)):
            if not (a<b and x<=y and (c is None or c>=a)):
                continue
            allowed=set(range(a,b)) if c is None else set(range(a,b))&set(range(a,c))
            possible=set(range(x,y+1))
            label=('paper-match-only' if possible<=allowed else
                   'revoked-or-outside-window' if possible.isdisjoint(allowed) else 'time-uncertain')
            self.assertEqual(classify(Approval(issued=a,until=b,revoked=c),
                                      Request(earliest=x,latest=y)),label)
            n+=1
        self.assertEqual(n,260)
    def test_context_and_authority(self):
        a,r=Approval(),Request()
        self.assertEqual(classify(a,replace(r,safety_evidence=False)),'context-block')
        self.assertEqual(classify(a,replace(r,safety_evidence=None)),'context-unknown')
        self.assertEqual(classify(replace(a,authority='third-party'),r),'authority-unverified')
        self.assertEqual(classify(None,r),'approval-missing')
    def test_bad_data(self):
        a,r=Approval(),Request()
        for x,y in ((a,replace(r,earliest=14)),(replace(a,revoked=0),r),
                    (a,replace(r,unit='paper-s')),(a,replace(r,safety_evidence=1))):
            with self.assertRaises(ValueError):
                classify(x,y)
    def test_no_real_permission(self):
        x=report()
        self.assertFalse(x['physical_work_authorized'])
        self.assertFalse(x['actual_activity_observed'])

if __name__=='__main__':
    if sys.argv[1:]==['report']:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
