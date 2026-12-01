"""Synthetic acquisition metadata and a deliberately leaking lookup baseline."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
import sys
import unittest


ROLES = ("train","validation","calibration","test")
AXES = ("session","day","room","device")


@dataclass(frozen=True)
class Frame:
    session: str
    day: str
    room: str
    device: str
    tick: int
    token: str
    label: int


def make(session, day, room, device, label):
    return tuple(Frame(session,day,room,device,k,"signature:"+session,label) for k in range(4))


A=make("sA","d1","r1","cam1",0)
B=make("sB","d2","r2","cam2",1)
C=make("sC","d3","r3","cam3",0)
D=make("sD","d4","r4","cam4",1)
E=make("sE","d5","r5","cam5",0)
F=make("sF","d6","r6","cam6",1)
FROZEN = {"train":A+B,"validation":C,"calibration":D,"test":E+F}
FROZEN_BUDGET = {**FROZEN,"train":A[:2]+B[:2],"test":E[2:]+F[2:]}
LEAKY = {"train":A[:2]+B[:2],"validation":C,"calibration":D,"test":A[2:]+B[2:]}


def audit(split):
    if set(split)!=set(ROLES) or any(not split[k] for k in ROLES):
        raise ValueError("split must freeze nonempty named roles")
    seen=set()
    for role in ROLES:
        for f in split[role]:
            identity=f.session,f.tick
            if identity in seen:
                raise ValueError("duplicate sample")
            if not all(getattr(f,k) for k in AXES) or f.tick<0 or f.label not in (0,1):
                raise ValueError("incomplete synthetic provenance")
            seen.add(identity)
    leaks=[]
    for a,b in combinations(ROLES,2):
        for axis in AXES:
            common=tuple(sorted(set(getattr(f,axis) for f in split[a]) &
                                set(getattr(f,axis) for f in split[b])))
            if common:
                leaks.append((a,b,axis,common))
    return tuple(leaks)


def lookup_score(train, test):
    if not test:
        raise ValueError("empty test set")
    memo={}
    for f in train:
        if f.token in memo and memo[f.token]!=f.label:
            raise ValueError("inconsistent training labels")
        memo[f.token]=f.label
    return (Fraction(sum(memo.get(f.token,0)==f.label for f in test),len(test)),
            Fraction(sum(f.token in memo for f in test),len(test)))


class Test(unittest.TestCase):
    def test_adjacent_frames_wrongly_make_simple_lookup_look_good(self):
        levels=[axis for a,b,axis,common in audit(LEAKY) if (a,b)==("train","test")]
        self.assertEqual(tuple(levels),AXES)
        self.assertEqual(lookup_score(LEAKY["train"],LEAKY["test"]),(1,1))

    def test_clean_roles_and_explicit_unseen_baseline(self):
        for split in (FROZEN,FROZEN_BUDGET):
            self.assertEqual(audit(split),())
            self.assertEqual(lookup_score(split["train"],split["test"]),(Fraction(1,2),0))
        self.assertEqual(tuple(len(FROZEN_BUDGET[k]) for k in ROLES),
                         tuple(len(LEAKY[k]) for k in ROLES))

    def test_new_session_is_not_enough_and_calibration_audited(self):
        change=dict(FROZEN)
        change["test"]=E+make("sG","d7","r4","cam7",1)
        self.assertEqual(audit(change),(("calibration","test","room",("r4",)),))

    def test_frozen_roles_no_sample_duplicate_or_missing(self):
        bad=dict(FROZEN)
        bad["test"]+=A[:1]
        with self.assertRaises(ValueError):
            audit(bad)
        with self.assertRaises(ValueError):
            audit({k:v for k,v in FROZEN.items() if k!="calibration"})


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name,split in (("frame-leak",LEAKY),("frozen-same-budget",FROZEN_BUDGET),("frozen-full",FROZEN)):
            print(name,{k:len(v) for k,v in split.items()},audit(split),
                  "accuracy,known_token_fraction",lookup_score(split["train"],split["test"]))
    else:
        raise SystemExit("usage: split_leakage.py [--test]")
