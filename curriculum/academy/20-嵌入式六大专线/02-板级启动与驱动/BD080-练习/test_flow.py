import itertools
import unittest
from dataclasses import replace
from flow import Evidence, decide

class TestFlow(unittest.TestCase):
    def test_independent_grid(self):
        names=('scope','quiet','ownership','baseline','witness')
        n=0
        for values,now in itertools.product(itertools.product((True,False,None),repeat=5),(3,4,5)):
            row=Evidence('W','W', now, 4, '首错甲', values)
            bad=tuple(k for k,v in zip(names,values) if v is False)
            missing=tuple(k for k,v in zip(names,values) if v is None)
            expected='deadline' if now==5 else 'blocked' if bad else 'pending-proof' if missing else 'review-ready'
            self.assertEqual(decide(row), (expected,bad,missing,'首错甲'))
            n+=1
        self.assertEqual(n,729)

    def test_examples(self):
        row=Evidence('W','W',4,4,'首错甲',(True,)*5)
        self.assertEqual(decide(row),('review-ready',(),(),'首错甲'))
        self.assertEqual(decide(replace(row,observed='late-other')),('unbound',(),(),'首错甲'))
        self.assertEqual(decide(replace(row,now=5)),('deadline',(),(),'首错甲'))

    def test_old_historical_first_is_unchanged(self):
        row=Evidence('W','W',2,4,'首错甲',(True,None,True,True,True))
        self.assertEqual(decide(row),('pending-proof',(),('quiet',),'首错甲'))
        self.assertEqual(decide(replace(row, gates=(True,)*5)),('review-ready',(),(),'首错甲'))
        self.assertEqual(decide(row),('pending-proof',(),('quiet',),'首错甲'))

    def test_bad_input(self):
        for row in (Evidence('W','W',True,4,'首错甲',(True,)*5),
                    Evidence('W','W',1,4,'首错甲',(True,)*4),
                    Evidence('W','W',1,4,'首错甲',(1,)*5)):
            with self.assertRaises(ValueError):
                decide(row)
