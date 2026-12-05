import itertools
import unittest
from paper_compare import DATA, DESIGN, contrast, summarize, toy_walk
class Audit(unittest.TestCase):
    def test_named(self):
        got=summarize(DATA)
        self.assertEqual(got["n"],12)
        self.assertEqual(got["totals"],((6,3,0,1,2),(7,1,2,0,2)))
        self.assertEqual(got["complete"],(4,1,2,2))
        self.assertEqual(got["gap_count"],(-1,3))
        self.assertEqual([[s[0] for s in g] for g in got["groups"].values()],[[4,3],[1,3],[1,1]])
        self.assertEqual(summarize(tuple(reversed(DATA))),got)
    def test_worlds(self):
        universe=tuple(itertools.product(("S","F-align","A","U"),repeat=2))
        options={"S":(1,),"F-align":(0,),"F-place":(0,),"A":(0,),"U":(0,1)}
        def worlds(pairs):
            return {sum(v[1::2])-sum(v[::2])
                    for v in itertools.product(*(options[x] for pair in pairs for x in pair))}
        for pairs in itertools.product(universe,repeat=3):
            values=worlds(pairs)
            self.assertEqual(contrast(pairs),(min(values),max(values)))
        self.assertEqual(worlds(tuple((a,b) for k,a,b in DATA)),{-1,0,1,2,3})
    def test_missing_or_wrong(self):
        self.assertEqual(summarize(DATA[:-1])["n"],len(DESIGN))
        self.assertEqual(summarize(())["gap_count"],(-12,12))
        for invalid in (DATA+(DATA[0],),(("bad","S","S"),),((DESIGN[0],"S","bad"),)):
            with self.assertRaises(ValueError): summarize(invalid)
    def test_toy(self):
        cases={("rules",False):("good","good","good"),("rules",True):("good","bad","good"),
               ("demo-only",False):("good","good","good"),("demo-only",True):("good","bad","bad")}
        for k,v in cases.items(): self.assertEqual(toy_walk(*k),v)
