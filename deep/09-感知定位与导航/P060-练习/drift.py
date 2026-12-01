"""Deterministic synthetic pure-odometry replay; no inputs or devices."""
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction as F
import math
import sys
import unittest

KINDS = ("clean","static","repeat","low_parallax","corridor")


@dataclass(frozen=True)
class Delta:
    x: F
    y: F
    quality: str = "full"


def case(name):
    if name not in KINDS:
        raise ValueError(name)
    truth = ((0,0), (0,0), (0,0), (0,0), (0,0), (0,0)) if name=="static" else (
            (1,0), (1,0), (1,0), (0,1), (0,1), (1,0))
    obs = tuple(Delta(F(x), F(y)) for x,y in truth)
    if name=="static":
        obs = tuple(replace(d,y=F(1,20)) for d in obs)
    elif name=="repeat":
        obs=obs[:2]+(Delta(F(4),F(0),"alias"),)+obs[3:]
    elif name=="low_parallax":
        obs=obs[:2]+(Delta(F(0),F(0),"nonmetric"),)+obs[3:]
    elif name=="corridor":
        obs=obs[:3]+(Delta(F(0),F(1,2),"partial"),
                     Delta(F(0),F(1,2),"partial"))+obs[5:]
    return truth,obs


def replay(name, guarded):
    truth,obs = case(name)
    p=(F(0),F(0))
    q=(F(0),F(0))
    distance=0
    rows=[]
    gap=False
    for k,((x,y),d) in enumerate(zip(truth,obs,strict=True),1):
        p=(p[0]+x,p[1]+y)
        distance += abs(x)+abs(y)  # cardinal paths only, equals Euclidean path length here
        source_status=d.quality
        if guarded and source_status!="full":
            gap=True
            status="rejected_increment"
        elif gap:
            status="broken_chain"
        else:
            status="usable"
            q=(q[0]+d.x,q[1]+d.y)
        err2=sum((a-b)**2 for a,b in zip(q,p,strict=True)) if status=="usable" else None
        rows.append((k, distance,p,q if err2 is not None else None,
                     source_status,status,err2))
    return rows


def metrics(rows):
    evidence=Counter(row[5] for row in rows)
    valid_errors=[r[6] for r in rows if r[6] is not None]
    endpoint=rows[-1][6]
    distance=rows[-1][1]
    return (evidence,len(rows),next((r[0] for r in rows if r[6] is None),None),
            max(valid_errors,default=None),endpoint,
            math.sqrt(endpoint)/distance if endpoint is not None and distance else None)


class Tests(unittest.TestCase):
    def test_independent_clean_and_static_hand(self):
        c=metrics(replay("clean",True))
        self.assertEqual(c[2:],(None,0,0,0.0))
        s=metrics(replay("static",True))
        self.assertEqual(s[2:],(None,F(9,100),F(9,100),None))

    def test_alias_first_loss_and_wrong_endpoint(self):
        a=metrics(replay("repeat",False))
        b=metrics(replay("repeat",True))
        self.assertEqual(a[2:],(None,F(9),F(9),.5))
        self.assertEqual(b[2:],(3,F(0),None,None))

    def test_partial_and_nonmetric_are_different_reasons(self):
        a=replay("corridor",True)
        b=replay("low_parallax",True)
        self.assertEqual(a[3][4:6],("partial","rejected_increment"))
        self.assertEqual(b[2][4:6],("nonmetric","rejected_increment"))
        self.assertEqual(a[-1][5],"broken_chain")

    def test_known_path_length_not_displacement(self):
        rows=replay("clean",False)
        self.assertEqual((rows[-1][1],rows[-1][2]),(6,(4,2)))

    def test_fixed_denominator(self):
        for k in KINDS:
            for guarded in (True,False):
                rows=replay(k,guarded)
                count,n,*_=metrics(rows)
                self.assertEqual((tuple(r[0] for r in rows),sum(count.values()),n),
                                 ((1,2,3,4,5,6),6,6))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for kind in KINDS:
            for policy in (False,True):
                print(kind,"guard" if policy else "plain",metrics(replay(kind,policy)))
    else:
        raise SystemExit("usage: drift.py [--test]")
