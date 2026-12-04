import unittest
from fractions import Fraction
from itertools import product
from model import account,fixture

class TestPages(unittest.TestCase):
    def test_fixed(self):
        f=fixture()
        n,rows=account(**f)
        self.assertEqual(n,12288)
        self.assertEqual(rows["a"],dict(span=16384,rss=12288,pss=Fraction(20480,3),
                         anon=12288,private=4096,anon_private=4096))
        self.assertEqual(rows["b"],dict(span=8192,rss=8192,pss=Fraction(16384,3),
                         anon=4096,private=4096,anon_private=0))
        self.assertEqual(sum(r["pss"] for r in rows.values()),n)
        self.assertEqual(account(**dict(f,pages=f["pages"][::-1])),(n,rows))
        with self.assertRaises(ValueError):
            account(**dict(f,pages=f["pages"]+[["fresh","file",True,[["a","reserve"]]]]))
        with self.assertRaises(ValueError):
            account(**dict(f,pages=[["x","file",True,[["missing","slot"]]]]))

    def test_reference(self):
        slots=[("a","u"),("a","v"),("b","x"),("c","y")]
        for mask,backing,live,size in product(range(1,16),("anonymous","file"),(False,True),(3,4,5,4096)):
            refs=[list(s) for i,s in enumerate(slots) if mask&(1<<i)]
            resident,got=account(size,["a","b","c"],[["p",backing,live,refs]])
            self.assertEqual(resident,size if live else 0)
            self.assertEqual(sum(v["pss"] for v in got.values()),resident)
            for p in got:
                count=sum(ref[0]==p for ref in refs)
                expected_rss=size*count if live else 0
                expected_private=expected_rss if mask.bit_count()==1 else 0
                self.assertEqual(got[p],dict(span=count*size,rss=expected_rss,
                    pss=Fraction(expected_rss,mask.bit_count()),
                    anon=expected_rss if backing=="anonymous" else 0,private=expected_private,
                    anon_private=expected_private if backing=="anonymous" else 0))
