"""Synthetic, finite, offline acceptance. No device or interface access."""
from itertools import product
import unittest

UNKNOWN = None


def audit(rows, ttl):
    findings = []
    for t, c, active, source, ready, fault, a, b in rows:
        # Impossible observed pairs take precedence over missing evidence.
        if a is True and b is True:
            findings.append("overlap")
            continue
        if None in (ready, fault, a, b):
            findings.append("unverified")
            continue
        if not ready or fault:
            findings.append("blocked-violation" if a or b else "blocked")
            continue
        if active is UNKNOWN or source is UNKNOWN:
            findings.append("unverified")
            continue
        if not 0 <= source <= t or not 0 <= active <= 4 or not 0 <= c <= 4:
            findings.append("contradiction")
            continue
        if t-source > ttl:
            findings.append("expired-violation" if a or b else "expired")
        else:
            expected = c < active
            findings.append("eligible" if (a,b) == (expected,not expected) else "mismatch")
    return tuple(findings)


def fixture():
    return (
        (0,0,2,0,False,False,False,False),
        (1,1,2,0,True,False,True,False),
        (2,2,2,0,True,False,False,True),
        (3,3,2,0,True,False,False,False),
        (4,4,2,0,True,True,False,False),
        (5,3,2,0,True,None,False,False),
        (6,2,3,5,True,False,True,False),
        (7,1,3,5,True,False,True,False),
    )


class Lab(unittest.TestCase):
    def test_gold(self):
        self.assertEqual(audit(fixture(), 2), (
            "blocked","eligible","eligible","expired",
            "blocked","unverified","eligible","eligible"))
        self.assertEqual(audit(fixture()[:5], 2), audit(fixture(), 2)[:5])

    def test_mutations(self):
        for i, j, value, expected in (
            (0,6,True,"blocked-violation"), (1,7,True,"overlap"),
            (2,7,False,"mismatch"), (3,7,True,"expired-violation"),
            (4,5,None,"unverified"), (5,6,None,"unverified"),
            (6,3,7,"contradiction"), (7,2,None,"unverified"),
        ):
            rows = list(fixture())
            r = list(rows[i]); r[j] = value
            rows[i] = tuple(r)
            self.assertEqual(audit(rows, 2)[i],expected)

    def test_independent_sets(self):
        checked = 0
        for state, fault, pair, age, c, compare in product(
                (False, True), (False, True), product((False,True),repeat=2),
                (0,1,2,3),(0,1,2,3,4),(0,1,2,3,4)):
            a,b = pair
            # Compare the set of marked permissions with the required set.
            observed = {tag for tag, mark in zip("AB", pair) if mark}
            blocked = not (state and not fault)
            if blocked or age > 2:
                ideal = set()
                ok, bad = ("blocked","blocked-violation") if blocked else ("expired","expired-violation")
            else:
                ideal = {"A"} if c in range(compare) else {"B"}
                ok,bad = "eligible","mismatch"
            verdict = "overlap" if len(observed)==2 else ok if observed==ideal else bad
            self.assertEqual(audit([(5,c,compare,5-age,state,fault,a,b)],2),(verdict,))
            checked += 1
        self.assertEqual(checked,1600)


if __name__ == "__main__":
    unittest.main()
