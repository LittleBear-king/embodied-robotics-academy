from itertools import product
import unittest
from model import rows, compare_bounds

class Tests(unittest.TestCase):
    def test_receipts(self):
        cases=list(rows())
        self.assertEqual(len(cases),22)
        for name,a,b in cases:
            with self.subTest(case=name):
                self.assertEqual(a,b)

    def test_exhaustive_windows(self):
        ident=dict(boot="p",scope="g",resource="io",line="some",epoch="1",clock="us")
        count=0
        for n in range(1,8):
            paths=list(product((0,1), repeat=n))
            for total in range(n+1):
                for w in range(1,n+1):
                    counts={sum(p[i:i+w]) for p in paths if sum(p)==total
                            for i in range(n-w+1)}
                    for threshold in range(1,w+1):
                        matches={c>=threshold for c in counts}
                        state="UNKNOWN" if len(matches)>1 else "ALWAYS" if True in matches else "NEVER"
                        self.assertEqual(compare_bounds(dict(ident,t=0,total=0),
                                         dict(ident,t=n,total=total),w,threshold),
                                         [state,min(counts),max(counts)])
                        count+=1
        self.assertEqual(count,546)
