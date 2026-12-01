"""Offline fatigue bookkeeping with synthetic point values, never a life prediction."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Band:
    label: str
    low_mpa: int
    high_mpa: int
    cycles: int

    def stress(self):
        if (any(type(x) is not int for x in (self.low_mpa,self.high_mpa,self.cycles))
            or self.cycles <= 0 or self.high_mpa <= self.low_mpa):
            raise ValueError("invalid teaching band")
        return F(self.high_mpa-self.low_mpa,2), F(self.high_mpa+self.low_mpa,2)


A = (Band("low",-30,30,12000),Band("middle",-60,60,900),Band("high",-100,100,25))
B = (*A[:2], Band("high",-100,100,250))
PAPER_SN = {(F(30), F(0)): 1000000, (F(60),F(0)):100000, (F(100),F(0)):10000}


def analyze(spectrum, point_table):
    rows=[]
    for band in spectrum:
        a,m=band.stress()
        n=point_table.get((a,m))
        if n is not None and (type(n) is not int or n<=0):
            raise ValueError("reference N must be a positive integer")
        rows.append((band.label,a,m,band.cycles,n,None if n is None else F(band.cycles,n)))
    if not rows:
        raise ValueError("empty spectrum")
    partial=sum((r[-1] for r in rows if r[-1] is not None), F(0))
    return rows, partial, partial if all(r[-1] is not None for r in rows) else None


class Checks(unittest.TestCase):
    def test_range_mean_not_maximum(self):
        self.assertEqual(Band("shifted",-20,100,25).stress(), (F(60),F(40)))
        self.assertEqual(Band("high",-100,100,25).stress(), (F(100),F(0)))

    def test_exact_known_only_teaching(self):
        a, partial, total=analyze(A,PAPER_SN)
        self.assertEqual([x[-1] for x in a],[F(3,250),F(9,1000),F(1,400)])
        self.assertEqual((partial,total), (F(47,2000), F(47,2000)))

    def test_equal_peak_not_equal_bookkeeping(self):
        self.assertEqual(max(x.high_mpa for x in A),max(x.high_mpa for x in B))
        self.assertEqual(analyze(B,PAPER_SN)[2],F(23,500))

    def test_reorder_does_not_certify_sequence_invariance(self):
        self.assertEqual(analyze(A,PAPER_SN)[2],analyze(tuple(reversed(A)),PAPER_SN)[2])
        self.assertNotEqual(A,tuple(reversed(A)))

    def test_missing_and_out_of_range_keep_total_unknown(self):
        rows,partial,total=analyze(A,{k:v for k,v in PAPER_SN.items() if k[0]!=100})
        self.assertEqual(partial,F(21,1000))
        self.assertIsNone(total)
        self.assertIsNone(rows[-1][-1])
        self.assertIsNone(analyze((*A,Band("midpoint",-45,45,10)),PAPER_SN)[2])
        self.assertIsNone(analyze((*A,Band("mean moved",-20,100,10)),PAPER_SN)[2])
        self.assertEqual(analyze(A,{})[1:],(F(0),None))

    def test_bad_inputs_not_zero_damage(self):
        for s in ((),(Band("bad",20,-10,1),),(Band("bad",-30,30,True),)):
            with self.assertRaises(ValueError):
                analyze(s,PAPER_SN)
        with self.assertRaises(ValueError):
            analyze(A,{(F(30),F(0)):0})


if __name__ == "__main__":
    for label, bands, table in (("A teaching",A,PAPER_SN),("B teaching",B,PAPER_SN),
                                ("A blank actual reference (no estimate)",A,{})):
        rows,subtotal,total=analyze(bands,table)
        print(label)
        for name, amplitude, mean, n, N, d in rows:
            print(name,"MPa amplitude/mean",amplitude,mean,"n",n,"N",N,"d",d)
        print("covered subtotal",subtotal,"combined index",total)
    unittest.main(verbosity=2)
