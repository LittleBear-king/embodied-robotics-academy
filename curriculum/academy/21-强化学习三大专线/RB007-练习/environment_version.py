"""Tiny deterministic paper environment; no simulator, assets or hardware."""
from dataclasses import asdict,dataclass,replace
from hashlib import sha256
import json
import sys
import unittest

@dataclass(frozen=True)
class Env:
    name: str = "paper-duck"
    revision: str = "contract-1"
    model: str = "duck-shape-v1"
    step_ms: int = 2
    hold: int = 2
    signal_line_mm: int = 4
    target_mm: int = 50
    horizon: int = 3
    observation: tuple = ("time_ms","position_mm","signal")
    reset_rule: str = "seed-parity-mm"

BASE=Env()
ACTIONS=(1,0,1)

def canonical(e):
    return json.dumps(asdict(e),sort_keys=True,separators=(",",":")).encode("utf-8")

def identity(e):
    return sha256(canonical(e)).hexdigest()

def valid(e):
    if (e.revision!="contract-1" or e.observation!=BASE.observation
            or e.reset_rule!=BASE.reset_rule or e.model!="duck-shape-v1"
            or any(type(x) is not int or x<=0 for x in (e.step_ms,e.hold,e.horizon))
            or any(type(x) is not int or x<0 for x in (e.signal_line_mm,e.target_mm))):
        raise ValueError("unknown environment contract")

def replay(e=BASE,actions=ACTIONS,seed=20,expected_id=None):
    valid(e)
    if expected_id is not None and identity(e)!=expected_id:
        raise ValueError("manifest mismatch")
    if (type(seed) is not int or seed<0 or type(actions) is not tuple
            or any(type(a) is not int or a not in (-1,0,1) for a in actions)):
        raise ValueError("input")
    x,t=seed%2,0
    audit=[]
    for k,a in enumerate(actions,1):
        for _ in range(e.hold):
            x+=a*e.step_ms
            t+=e.step_ms
        terminated=x>=e.target_mm
        truncated=k>=e.horizon and not terminated
        audit.append((k,t,x,x>=e.signal_line_mm,terminated,truncated))
        if terminated or truncated:
            break
    return tuple(audit)

def first_delta(x,y):
    for i,(a,b) in enumerate(zip(x,y),1):
        if a!=b:
            return i,a,b
    return (min(len(x),len(y))+1,None,len(y)-len(x)) if len(x)!=len(y) else None

class Cases(unittest.TestCase):
    def test_base_frozen(self):
        q=((1,4,4,True,False,False),(2,8,4,True,False,False),
           (3,12,8,True,False,True))
        self.assertEqual(replay(),q)
        self.assertEqual(replay(expected_id=identity(BASE)),q)

    def test_same_label_changed_semantics_and_hidden_prefix(self):
        v=replace(BASE,signal_line_mm=5)
        self.assertEqual(v.name,BASE.name)
        self.assertNotEqual(identity(v),identity(BASE))
        self.assertEqual(replay(v)[-1],replay()[-1])
        self.assertEqual(first_delta(replay(),replay(v)),
            (1,(1,4,4,True,False,False),(1,4,4,False,False,False)))

    def test_time_and_hold(self):
        for v in (replace(BASE,step_ms=1),replace(BASE,hold=1)):
            self.assertEqual(replay(v)[0],(1,2,2,False,False,False))
            self.assertNotEqual(identity(v),identity(BASE))
        self.assertNotEqual(identity(replace(BASE,hold=1)),identity(replace(BASE,step_ms=1)))

    def test_terminal_vs_truncated(self):
        self.assertEqual(replay(replace(BASE,target_mm=8))[-1][-2:],(True,False))
        self.assertEqual(replay()[-1][-2:],(False,True))
        self.assertEqual(len(replay(replace(BASE,horizon=2))),2)
        self.assertEqual(first_delta(replay()[:2],replay())[0],3)

    def test_seed_not_whole_version(self):
        self.assertEqual(replay(seed=20),replay(seed=22))
        self.assertEqual(replay(seed=21)[0][2],5)
        self.assertNotEqual(replay(),replay(replace(BASE,signal_line_mm=5)))

    def test_reject_wrong_manifest_and_schema(self):
        for e in (replace(BASE,observation=BASE.observation[::-1]),replace(BASE,hold=True)):
            with self.assertRaises(ValueError):
                replay(e)
        with self.assertRaisesRegex(ValueError,"input"):
            replay(actions=iter(ACTIONS))
        with self.assertRaisesRegex(ValueError,"manifest mismatch"):
            replay(replace(BASE,signal_line_mm=5),expected_id=identity(BASE))

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        for label,v in [("base",BASE),("line-only",replace(BASE,signal_line_mm=5)),
                        ("step-only",replace(BASE,step_ms=1)),("hold-only",replace(BASE,hold=1)),
                        ("terminal",replace(BASE,target_mm=8))]:
            print(label,identity(v),replay(v),"first-delta",first_delta(replay(),replay(v)))
    else:
        unittest.main()
