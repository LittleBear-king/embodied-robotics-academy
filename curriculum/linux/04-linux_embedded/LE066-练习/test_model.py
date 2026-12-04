import itertools
import unittest
from fractions import Fraction
from model import fixture, rotate, retain, write

class LedgerTests(unittest.TestCase):
    def test_reference(self):
        f=fixture()
        self.assertEqual(write(f["steady"]),dict(payload=[16000000,28800000],
            archive=[4000000,14400000],pre_log=[5000000,16400000],
            post_log=[21000000,45200000],pre_total=[11000000,25400000],
            post_total=[27000000,54200000],media=None))
        self.assertEqual(rotate(f["rotation"]),dict(levels=[520,680,710,780,680],
                         peak=780,fits=False))
        self.assertEqual(retain(f["retention"]),dict(kept=3,used=330,passes=True))

    def test_independent_small_world(self):
        c=dict(records=[2,4],size=[3,5],ratio=[[1,3],[1,1]],metadata=[1,3],base=[0,2],media=None)
        pairs=[]
        for a,b,k,d,e in itertools.product(range(2,5),range(3,6),range(1,4),range(1,4),range(3)):
            raw=a*b
            r=Fraction(raw*k,3)
            small=next(i for i in range(raw+1) if Fraction(i)>=r)
            pairs.append((small+d+e,raw+small+d+e))
        got=write(c)
        self.assertEqual(got["pre_total"],[min(x[0] for x in pairs),max(x[0] for x in pairs)])
        self.assertEqual(got["post_total"],[min(x[1] for x in pairs),max(x[1] for x in pairs)])

    def test_independent_prefix(self):
        c=fixture()["rotation"]
        events={key:(-1 if key=="remove" else 1)*c[key]
                for key in ("raw","other","archive","remove")}
        fits=0
        for seq in itertools.permutations(events):
            if seq.index("raw")>seq.index("archive"):
                continue
            independent=[c["start"]+sum(events[k] for k in seq[:i]) for i in range(5)]
            got=rotate(c|dict(order=seq))
            self.assertEqual(got["levels"],independent)
            fits+=got["fits"]
        self.assertEqual(fits,9)

    def test_retention_exhaustive(self):
        for ds in itertools.product([0,1,2],repeat=4):
            for cap in range(9):
                candidates=[i for i in range(5) if sum(ds[4-i:])<=cap]
                got=retain(dict(budget=cap,days=ds,required=3))
                self.assertEqual(got["kept"],max(candidates))
                self.assertEqual(got["used"],sum(ds[4-max(candidates):]))

    def test_missing_or_supplied_media(self):
        c=fixture()["steady"]
        self.assertIsNone(write(c)["media"])
        self.assertEqual(write(c|dict(media=[[1,1],[2,1]]))["media"],
                         dict(pre=[11000000,50800000],post=[27000000,108400000]))

    def test_validation(self):
        c=fixture()["steady"]
        for patch in (dict(records=[True,3]),dict(size=[-1,5]),dict(base=[2,1]),
                      dict(ratio=[[1,0],[2,3]]),dict(media=[[2,1],[1,1]])):
            with self.assertRaises(ValueError):
                write(c|patch)
        c=fixture()["rotation"]
        with self.assertRaises(ValueError):
            rotate(c|dict(order=["archive","other","raw","remove"]))
