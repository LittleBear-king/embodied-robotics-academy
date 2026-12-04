"""Synthetic exact-arithmetic optimizer/schedule ledger. Standard library only."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
import json
import sys
import unittest

VERSION = "paper-lr-clock-v1"
CONFIG = "quadratic;theta0=0;lr=(4,3,2,1)/8;target=1"
TABLE = tuple(Q(i,8) for i in (4,3,2,1))
MODES = frozenset(("attempt", "commit"))

@dataclass(frozen=True)
class State:
    mode: str
    attempts: int = 0
    commits: int = 0
    theta: Q = Q(0)
    version: str = VERSION
    config: str = CONFIG

def validate(s):
    if s.version != VERSION or s.config != CONFIG or s.mode not in MODES:
        raise ValueError("contract")
    if type(s.attempts) is not int or type(s.commits) is not int:
        raise ValueError("counter-type")
    if not 0 <= s.commits <= s.attempts <= len(TABLE) or type(s.theta) is not Q:
        raise ValueError("state-range")

def replay(s, decisions):
    validate(s)
    trace = []
    for granted in decisions:
        if type(granted) is not bool or s.attempts == len(TABLE):
            raise ValueError("invalid-attempt")
        k = s.attempts if s.mode == "attempt" else s.commits
        eta = TABLE[k]
        before = s.theta
        after = before - eta*(before-1) if granted else before
        s = replace(s,attempts=s.attempts+1,commits=s.commits+int(granted),theta=after)
        trace.append((k,str(eta),granted,str(before),str(after)))
    return s, trace

def report():
    z = {}
    for name in ("attempt", "commit"):
        state, trace = replay(State(name),(True,False,True,True))
        z[name] = dict(attempts=state.attempts, commits=state.commits,
                       theta=str(state.theta), loss=str((state.theta-1)**2/2),
                       trace=trace)
    return dict(contract=VERSION, config=CONFIG, scalars="dimensionless", runs=z)

class Verify(unittest.TestCase):
    def test_fixed_outcome(self):
        r = report()["runs"]
        self.assertEqual(r["attempt"]["theta"],"43/64")
        self.assertEqual(r["commit"]["theta"],"49/64")
        self.assertEqual(r["attempt"]["loss"],"441/8192")
        self.assertEqual(r["commit"]["loss"],"225/8192")
        self.assertEqual(r["attempt"]["commits"],r["commit"]["commits"])

    def test_budget_and_closed_form(self):
        cases = 0
        for n in range(5):
            for decision in product((False,True),repeat=n):
                for name in ("attempt","commit"):
                    s, _ = replay(State(name),decision)
                    indices = [i for i, ok in enumerate(decision) if ok]
                    if name == "commit":
                        indices = list(range(sum(decision)))
                    q = Q(1)
                    for i in indices:
                        q *= Q(4+i,8)
                    self.assertEqual(1-s.theta,q)
                    self.assertEqual((s.attempts,s.commits),(n,sum(decision)))
                    cases += 1
        self.assertEqual(cases,62)

    def test_pause_exact(self):
        cases = 0
        for d in product((False,True),repeat=4):
            for mode in MODES:
                exact, whole = replay(State(mode),d)
                for k in range(5):
                    before, left = replay(State(mode),d[:k])
                    st, right = replay(before,d[k:])
                    self.assertEqual((st,left+right),(exact,whole))
                    cases += 1
        self.assertEqual(cases,160)

    def test_incomplete_checkpoint_bad(self):
        head, _ = replay(State("attempt"),(True,False))
        counterfeit = replace(head,attempts=head.commits)
        good, _ = replay(head,(True,True))
        bad, _ = replay(counterfeit,(True,True))
        self.assertNotEqual((good.attempts,good.theta),(bad.attempts,bad.theta))
        self.assertEqual((good.theta,bad.theta),(Q(43,64),Q(49,64)))

    def test_one_version_and_limit(self):
        for initial in (replace(State("commit"),version="later"),
                        replace(State("commit"),config="same-name-different-rates"),
                        replace(State("commit"),attempts=1,commits=2),
                        replace(State("commit"),attempts=True,commits=0)):
            with self.assertRaises(ValueError):
                replay(initial,())
        with self.assertRaises(ValueError):
            replay(State("commit"),(True,)*5)
        with self.assertRaises(ValueError):
            replay(State("commit"),(1,))

    def test_legal_checkpoint_needs_provenance(self):
        a, _ = replay(State("commit"),(True,False))
        forged = replace(a,theta=Q(1,4))
        af, _ = replay(a,(True,True))
        ff, _ = replay(forged,(True,True))
        self.assertNotEqual(af.theta,ff.theta)

if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main(verbosity=2)
