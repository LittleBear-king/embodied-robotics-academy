import itertools
import unittest
from alternatives import Evidence, assess

class TestAlternatives(unittest.TestCase):
    def test_independent_sets(self):
        permits = {None:set(range(8)), 'ordered':{1,7}, 'reversed':{3,5},
                   'silent':{0,2,4,6}}
        rows = tuple(itertools.product((False,True),repeat=3))
        n=0
        for w,c,r,report in itertools.product((None,False,True),(None,False,True),
                                              (None,False,True),permits):
            candidates=permits[report].copy()
            for col,x in enumerate((w,c,r)):
                if x is not None:
                    candidates.intersection_update(i for i, row in enumerate(rows) if row[col] is x)
            worlds=tuple(rows[i] for i in sorted(candidates))
            result=('conflict' if not worlds else 'one-in-model' if len(worlds)==1 else 'ambiguous')
            self.assertEqual(assess(Evidence(True,w,c,r,report)),(result,worlds))
            n+=1
        self.assertEqual(n,108)

    def test_even_and_odd(self):
        self.assertEqual(assess(Evidence(True,None,None,True,'ordered')),
                         ('ambiguous',((False,False,True),(True,True,True))))
        self.assertEqual(assess(Evidence(True,None,None,True,'reversed')),
                         ('ambiguous',((False,True,True),(True,False,True))))
        self.assertEqual(assess(Evidence(True,True,None,True,'reversed')),
                         ('one-in-model',((True,False,True),)))

    def test_unbound_and_conflict(self):
        self.assertEqual(assess(Evidence(False,True,True,True,'reversed')),('unbound',()))
        self.assertEqual(assess(Evidence(True,True,True,True,'reversed')),('conflict',()))
        self.assertEqual(len(assess(Evidence(True,None,None,None,'silent'))[1]),4)
        self.assertEqual(len(assess(Evidence(True,None,None,None,None))[1]),8)

    def test_malformed(self):
        with self.assertRaises(ValueError):
            assess(Evidence(True,True,True,0,'reversed'))
