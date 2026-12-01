"""Synthetic end-to-end ledger; no clocks, services, networking or robots."""
from dataclasses import dataclass
from fractions import Fraction
from heapq import nsmallest
import unittest


@dataclass(frozen=True)
class Row:
    ident: str
    begin: int
    due: int
    stamps: tuple
    outcome: str


def draft():
    return (
        Row("A",0,5,(0,1,2,4),"done"),
        Row("B",1,6,(1,2,5,6),"done"),
        Row("C",2,7,(2,6,8,9),"done"),
        Row("D",3,8,(3,4),"drop"),
        Row("E",4,9,(4,6),"open"),
        Row("F",5,10,(5,7,9),"missing"),
        Row("G",9,14,(9,),"open"),
    )


def nearest_rank(samples,p):
    if not samples or not 0 < p <= 1:
        raise ValueError("no well-defined percentile")
    q=p*len(samples)
    k=(q.numerator+q.denominator-1)//q.denominator
    return nsmallest(k,samples)[-1]


def digest(rows,end):
    ids=set()
    out={"done":{},"late":[],"drop":[],"open_late":[],"open":[],"missing":[]}
    for r in rows:
        if r.ident in ids or not r.begin<=r.due or r.begin>end or r.stamps[0]!=r.begin:
            raise ValueError("invalid identity or boundary")
        if any(a>b for a,b in zip(r.stamps,r.stamps[1:])) or r.stamps[-1]>end:
            raise ValueError("non-monotonic or future")
        ids.add(r.ident)
        if r.outcome=="done":
            if len(r.stamps)!=4:
                raise ValueError("incomplete finish")
            total=r.stamps[-1]-r.begin
            out["done"][r.ident]=(total,tuple(b-a for a,b in zip(r.stamps,r.stamps[1:])))
            if r.stamps[-1]>r.due:
                out["late"].append(r.ident)
        elif r.outcome=="open":
            out["open_late" if end>r.due else "open"].append(r.ident)
        elif r.outcome in ("drop","missing"):
            out[r.outcome].append(r.ident)
        else:
            raise ValueError("invalid outcome")
    return out


class Tests(unittest.TestCase):
    def test_classification(self):
        d=digest(draft(),12)
        self.assertEqual((d["late"],d["drop"],d["open_late"],d["open"],d["missing"]),
                         (["C"],["D"],["E"],["G"],["F"]))

    def test_stage_sum_by_id(self):
        d=digest(draft(),12)["done"]
        self.assertEqual(d,{"A":(4,(1,1,2)),"B":(5,(1,3,1)),"C":(7,(4,2,1))})
        self.assertTrue(all(a==sum(b) for a,b in d.values()))

    def test_conditional_quantile(self):
        sizes=[x[0] for x in digest(draft(),12)["done"].values()]
        self.assertEqual(nearest_rank(sizes,Fraction(1,2)),5)
        self.assertEqual(nearest_rank(sizes,Fraction(95,100)),7)

    def test_missing_not_known_failure(self):
        d=digest(draft(),12)
        known_bad=sum(len(d[k]) for k in ("late","drop","open_late"))
        self.assertEqual((known_bad,len(draft())-len(d["open"])),(3,6))
        self.assertEqual((Fraction(3,6),Fraction(4,6)),(Fraction(1,2),Fraction(2,3)))

    def test_reject_bad_time_and_duplicate(self):
        for bad in ((Row("X",0,5,(0,3,2,4),"done"),), draft()+draft()[:1],
                    (Row("Y",0,5,(0,2,15),"missing"),)):
            with self.assertRaises(ValueError):
                digest(bad,12)


if __name__=="__main__":
    unittest.main(verbosity=2)
