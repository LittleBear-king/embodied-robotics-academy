"""Offline artificial plateau residual and dependence exercise."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import permutations, product
import json
import sys
import unittest


@dataclass(frozen=True)
class Row:
    tick: int
    value: int | None
    reference: int | None = 20
    status: str = "valid"
    frame: str = "paper-foot-v1"


def audit(rows):
    order = (0, 10, 20, 30)
    by = {}
    for row in rows:
        if row.tick not in order or row.tick in by:
            raise ValueError("unexpected or duplicate tick")
        if row.frame != "paper-foot-v1":
            raise ValueError("wrong frame")
        if row.status not in ("valid", "saturated", "missing"):
            raise ValueError("unknown status")
        if row.status != "valid" and row.value is not None:
            raise ValueError("unqualified point")
        by[row.tick] = row
    usable, unavailable = [], {}
    for t in order:
        row = by.get(t)
        if row is None:
            unavailable[t] = "missing-row"
        elif row.status != "valid":
            unavailable[t] = row.status
        elif row.value is None:
            unavailable[t] = "missing-value"
        elif row.reference is None:
            unavailable[t] = "missing-reference"
        else:
            usable.append(row.value - row.reference)
    if usable:
        n = len(usable)
        mean = F(sum(usable), n)
        stats = dict(mean=mean, mad_abs=F(sum(map(abs, usable)), n),
                     mse=F(sum(e*e for e in usable), n),
                     spread=F(sum((e-mean)**2 for e in usable), n))
    else:
        stats = dict(mean=None, mad_abs=None, mse=None, spread=None)
    return {"planned":4, "qualified":len(usable), "unavailable":unavailable,
            "full_mean":stats["mean"] if len(usable) == 4 else None, **stats}


def mean_variance(n, shared, private):
    if not (n > 0 and shared >= 0 and private >= 0):
        raise ValueError("inadmissible variance contract")
    return shared + F(private, n)


A = tuple(Row(t, 22) for t in (0,10,20,30))
B = tuple(Row(t, y) for t,y in zip((0,10,20,30),(18,22,18,22)))
C = (A[0], replace(A[1], value=None, status="saturated"),
     replace(A[2], reference=None))


class Tests(unittest.TestCase):
    def test_plateau(self):
        a,b = audit(A),audit(B)
        self.assertEqual((a["mean"],b["mean"]),(2,0))
        self.assertEqual((a["mse"],b["mse"]),(4,4))
        self.assertEqual((a["spread"],b["spread"]),(0,4))
        self.assertEqual((a["mad_abs"],b["mad_abs"]),(2,2))

    def test_missing(self):
        c = audit(C)
        self.assertEqual((c["planned"],c["qualified"],c["mean"],c["full_mean"]),(4,1,2,None))
        self.assertEqual(c["unavailable"],{10:"saturated",20:"missing-reference",30:"missing-row"})
        self.assertEqual(audit([])["mse"],None)

    def test_invalid(self):
        for bad in (A+(A[0],), A[:-1]+(replace(A[-1], tick=40),),
                    A[:-1]+(replace(A[-1], frame="other"),),
                    A[:-1]+(replace(A[-1], status="saturated"),),
                    A[:-1]+(replace(A[-1], status="invented"),)):
            with self.assertRaises(ValueError):
                audit(bad)

    def test_permutations(self):
        for rows in permutations(B):
            self.assertEqual(audit(rows),audit(B))

    def test_exact_identities(self):
        ticks = (0,10,20,30)
        for v in product(range(-2,3),repeat=4):
            s = audit(Row(t,20+e) for t,e in zip(ticks,v))
            self.assertEqual(s["mse"],s["mean"]**2+s["spread"])
            self.assertEqual(16*s["spread"],sum((v[i]-v[j])**2
                                                 for i in range(4) for j in range(i)))

    def test_covariance_oracle(self):
        for n in range(1,7):
            for a,b in product(range(3),repeat=2):
                vals = [a*s+F(b*sum(x),n) for s,*x in product((-1,1),repeat=n+1)]
                self.assertEqual(sum(x*x for x in vals)/len(vals),mean_variance(n,a*a,b*b))
        for p in ((0,1,1),(4,-1,1),(4,1,-1)):
            with self.assertRaises(ValueError):
                mean_variance(*p)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps({"unit":"millimetre","fixture":"paper-noise-v1",
                          "A":audit(A),"B":audit(B),"C":audit(C),
                          "mean_var_N4_independent":mean_variance(4,0,4),
                          "mean_var_N4_shared":mean_variance(4,4,0)},
                         default=str,sort_keys=True,ensure_ascii=False))
    else:
        unittest.main()
