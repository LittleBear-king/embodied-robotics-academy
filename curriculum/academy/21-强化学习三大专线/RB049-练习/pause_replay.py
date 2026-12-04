"""Paper checkpoint and exact deterministic replay. No filesystem/network/device I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
import sys
import unittest

VERSION = "paper-pause-v1"
TAPE = (2,-1,3,-2)
RUN = "duck-paper-run-A"
CONFIG = "tape=(2,-1,3,-2);beta=1/2;eta=1/4"
FIELDS = frozenset(("version","run","config","cursor","theta","momentum"))

@dataclass(frozen=True)
class State:
    cursor: int = 0
    theta: Q = Q(0)
    momentum: Q = Q(0)

@dataclass(frozen=True)
class Ticket:
    parent: str
    slot: int
    target: int
    next_theta: Q
    next_momentum: Q

def token_pairs(items):
    out={}
    for k,v in items:
        if k in out:
            raise ValueError("duplicate-field")
        out[k]=v
    return out

def freeze(s):
    if type(s.cursor) is not int or not 0 <= s.cursor <= len(TAPE):
        raise ValueError("cursor")
    if type(s.theta) is not Q or type(s.momentum) is not Q:
        raise ValueError("fraction")
    return json.dumps(dict(version=VERSION,run=RUN,config=CONFIG,cursor=s.cursor,
                     theta=str(s.theta),momentum=str(s.momentum)),sort_keys=True,
                     separators=(",",":")).encode("ascii")

def digest(raw):
    return sha256(raw).hexdigest()

def restore(raw, expected_digest):
    if type(raw) is not bytes or digest(raw)!=expected_digest:
        raise ValueError("digest")
    p=json.loads(raw,object_pairs_hook=token_pairs)
    if type(p) is not dict or set(p)!=FIELDS:
        raise ValueError("fields")
    if (p["version"],p["run"],p["config"])!=(VERSION,RUN,CONFIG):
        raise ValueError("identity")
    if type(p["theta"]) is not str or type(p["momentum"]) is not str:
        raise ValueError("fraction-type")
    try:
        s=State(p["cursor"],Q(p["theta"]),Q(p["momentum"]))
    except (ValueError,ZeroDivisionError) as e:
        raise ValueError("fraction-format") from e
    if freeze(s)!=raw:
        raise ValueError("noncanonical")
    return s

def propose(s):
    parent=digest(freeze(s))
    if s.cursor==len(TAPE):
        raise ValueError("sealed")
    target=TAPE[s.cursor]
    m=s.momentum/2+s.theta-target
    return Ticket(parent,s.cursor,target,s.theta-m/4,m)

def accept(s,ticket):
    if type(ticket) is not Ticket or ticket != propose(s):
        raise ValueError("stale-or-altered-ticket")
    return State(s.cursor+1,ticket.next_theta,ticket.next_momentum)

def replay(s):
    trace=[]
    while s.cursor < len(TAPE):
        p=propose(s)
        s=accept(s,p)
        trace.append((p.slot,p.target,str(s.theta),str(s.momentum)))
    return s,trace

def report():
    baseline, trace=replay(State())
    s=accept(State(),propose(State()))
    u=propose(s)
    r=restore(freeze(s),digest(freeze(s)))
    resumed, resumed_trace = replay(r)
    wrong, _=replay(replace(r,momentum=Q(0)))
    return dict(contract=VERSION,config=CONFIG,units="dimensionless",baseline=trace,
                paused_cursor=s.cursor,pending_ticket_slot=u.slot,
                resumed=resumed_trace,resume_exact=resumed==baseline,
                final_theta=str(baseline.theta),final_momentum=str(baseline.momentum),
                missing_momentum_final_theta=str(wrong.theta))

class Verify(unittest.TestCase):
    def test_fixed_values(self):
        self.assertEqual(replay(State())[1],
          [(0,2,"1/2","-2"),(1,-1,"3/8","1/2"),(2,3,"31/32","-19/8"),
           (3,-2,"67/128","57/32")])

    def test_resume_before_after_proposal(self):
        end, baseline=replay(State())
        s=State()
        trials=0
        for i in range(5):
            for phase in ("before-propose","after-propose"):
                if i==4 and phase=="after-propose":
                    continue
                if phase=="after-propose":
                    pending=propose(s)
                    self.assertEqual(pending.slot,i)
                raw=freeze(s)
                r=restore(raw,digest(raw))
                actual, suffix=replay(r)
                self.assertEqual((actual,suffix),(end,baseline[i:]))
                trials += 1
            if i<4:
                s=accept(s,propose(s))
        self.assertEqual(trials,9)

    def test_exact_affine_independent(self):
        cases=0
        for i,q,m in product(range(4),range(-3,4),range(-3,4)):
            s=State(i,Q(q,3),Q(m,5))
            p=propose(s)
            # Direct affine form rather than the sequential optimizer.
            self.assertEqual(p.next_theta,Q(q,4)-Q(m,40)+Q(TAPE[i],4))
            self.assertEqual(p.next_momentum,Q(m,10)+Q(q,3)-Q(TAPE[i]))
            cases+=1
        self.assertEqual(cases,196)

    def test_altered_duplicate_and_wrong_parent(self):
        s=State()
        p=propose(s)
        with self.assertRaises(ValueError):
            accept(s,replace(p,next_theta=Q(0)))
        with self.assertRaises(ValueError):
            accept(replace(s,momentum=Q(1)),p)
        with self.assertRaises(ValueError):
            accept(accept(s,p),p)

    def test_restore_integrity_and_version(self):
        raw=freeze(State())
        with self.assertRaises(ValueError):
            restore(raw+b" ",digest(raw))
        for bad in (raw.replace(b'"cursor":0',b'"cursor":true'),
                    raw.replace(b'"paper-pause-v1"',b'"paper-pause-v2"'),
                    raw.replace(b'"theta":"0"',b'"theta":"0/1"'),
                    raw.replace(b'"theta":"0"',b'"theta":"0","theta":"0"'),
                    raw.replace(b'"duck-paper-run-A"',b'"duck-paper-run-B"')):
            with self.assertRaises(ValueError):
                restore(bad,digest(bad))

    def test_missing_momentum_not_equivalent(self):
        s=accept(State(),propose(State()))
        bad=replace(s,momentum=Q(0))
        self.assertEqual(replay(s)[0].theta,Q(67,128))
        self.assertEqual(replay(bad)[0].theta,Q(33,128))
        self.assertNotEqual(replay(s)[0].theta,replay(bad)[0].theta)

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
