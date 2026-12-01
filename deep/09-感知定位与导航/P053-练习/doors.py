"""Synthetic repeated landmarks, no dependencies."""
import sys
import unittest
from collections import Counter

TRAIN = {"left": (0, 0), "right": (2, 0), "marked": (9, 5)}
QUERY = (
    ("left", (0,0)),
    ("left", (2,0)),  # exact appearance alias, independent label still left
    ("left", (1,0)),
    ("right", (2,1)),
    ("right", (0,1)),
    ("marked", (9,6)),
    ("marked", (30,30)), # distractor handling
)


def candidates(q, db):
    return sorted((sum((a-b)**2 for a,b in zip(q,v,strict=True)), key)
                  for key,v in db.items())


def choose(q, db, rule):
    s = candidates(q, db)
    if not s:
        return None, "empty"
    d,key = s[0]
    if rule == "nearest":
        return key, "accepted"
    if rule != "unique":
        raise ValueError(rule)
    if len(s)<2:
        return None, "no_second"
    if d == s[1][0]:
        return None, "tie"
    if d > 9:
        return None, "absolute"
    # Distance ratio d1/d2 < 3/4, applied to squared distances.
    if 16*d >= 9*s[1][0]:
        return None, "ratio"
    return key, "accepted"


def tally(rule):
    matrix = Counter()
    reasons = Counter()
    for truth,q in QUERY:
        guess,reason = choose(q,TRAIN,rule)
        matrix[truth,guess] += 1
        reasons[reason] += 1
    return matrix,reasons


class Tests(unittest.TestCase):
    def test_hand_ranks(self):
        self.assertEqual(candidates((1,0), TRAIN),
                         [(1,"left"),(1,"right"),(89,"marked")])
        self.assertEqual(candidates((2,1), TRAIN),
                         [(1,"right"),(5,"left"),(65,"marked")])

    def test_explicit_absence_and_tie(self):
        self.assertEqual(choose((1,0),TRAIN,"unique"), (None,"tie"))
        self.assertEqual(choose((0,0),{"left": (0,0)},"unique"), (None,"no_second"))
        self.assertEqual(choose((0,0),{},"unique"), (None,"empty"))

    def test_separate_gates(self):
        self.assertEqual(choose((30,30),TRAIN,"unique"), (None,"absolute"))
        self.assertEqual(choose((0,0),{"a":(2,1),"b":(2,2)},"unique"), (None,"ratio"))
        self.assertEqual(choose((2,1),TRAIN,"unique"), ("right","accepted"))

    def test_alias_survives_uniqueness(self):
        self.assertEqual(choose((2,0),TRAIN,"unique"), ("right","accepted"))
        matrix,_ = tally("unique")
        self.assertEqual(matrix["left","right"],1)

    def test_denominator_and_unknown_column(self):
        base,_ = tally("nearest")
        strict,reasons = tally("unique")
        self.assertEqual(sum(base.values()),7)
        self.assertEqual(sum(strict.values()),7)
        self.assertEqual(sum(strict[k,k] for k in TRAIN),3)
        self.assertEqual(sum(strict[k,None] for k in TRAIN),2)
        self.assertEqual(reasons, {"accepted":5,"tie":1,"absolute":1})


if __name__ == "__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for rule in ("nearest","unique"):
            m,r=tally(rule)
            print(rule, "columns: left right marked reject", dict(r))
            for k in TRAIN:
                print(k, *(m[k,p] for p in (*TRAIN,None)))
    else:
        raise SystemExit("usage: doors.py [--test]")
