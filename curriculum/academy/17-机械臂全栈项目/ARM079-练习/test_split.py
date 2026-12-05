from dataclasses import replace
from itertools import combinations, product
from unittest import TestCase

from paper_split import Episode, split

ROWS = (
    Episode('a','s1','b1','f1',1,1),
    Episode('b','s2','b1','f2',3,3),
    Episode('c','s3','b2','f2',5,5),
    Episode('d','s4','b3','f3',1,2),
    Episode('e','s5','b4','f4',6,6),
    Episode('f','s6','b5','f5',4,4),
    Episode('g','s7','b6','f6',5,5),
    Episode('h','s7','b7','f7',6,6),
)

def independent(records, cut=4, gap=1):
    # Explicit relation matrix and Warshall closure, independently of union-find.
    index = tuple(records)
    n = len(index)
    relation = [[a.source==b.source or a.batch==b.batch or a.fixture==b.fixture
                 for b in index] for a in index]
    for k in range(n):
        for i,j in product(range(n),repeat=2):
            if relation[i][k] and relation[k][j]:
                relation[i][j] = True
    result = {}
    permitted_before = set(range(min([q.first for q in index] or [cut-gap]),cut-gap))
    permitted_after = set(range(cut+gap,max([q.last+1 for q in index] or [cut+gap])))
    for i in range(n):
        block = [r for j,r in enumerate(index) if relation[i][j]]
        days = [set(range(r.first,r.last+1)) for r in block]
        if all(d<=permitted_before for d in days):
            reason = 'train'
        elif all(d<=permitted_after for d in days):
            reason = 'review'
        elif all(d-permitted_before and d-permitted_after for d in days):
            reason = 'withheld_buffer'
        else:
            reason = 'withheld_mixed'
        result[tuple(sorted(r.name for r in block))] = reason
    return tuple(sorted(result.items()))

class SplitTest(TestCase):
    def test_example_and_bridge(self):
        expected = ((('a','b','c'),'withheld_mixed'),(('d',),'train'),
                    (('e',),'review'),(('f',),'withheld_buffer'),(('g','h'),'review'))
        self.assertEqual(split(ROWS),expected)
        self.assertEqual(split(reversed(ROWS)),expected)
        self.assertEqual(len({(r.source,r.batch,r.fixture) for r in ROWS}),8)
        clipped = dict(split(tuple(r for r in ROWS if r.name != 'b')))
        self.assertEqual((clipped[('a',)],clipped[('c',)]),('train','review'))

    def test_dates_identity_and_absence(self):
        a = Episode('a','k','shared','a',2,2)
        b = Episode('b','b','b','shared',5,5)
        self.assertEqual(split((a,b)),((('a',),'train'),(('b',),'review')))
        for days in ((2,3),(3,3),(4,4),(4,5),(2,5)):
            self.assertEqual(split((replace(a,first=days[0],last=days[1]),)),
                             ((('a',),'withheld_buffer'),))
        self.assertEqual(split((replace(a,first=4,last=4),),cut=4,gap=0),((('a',),'review'),))
        for bad in (replace(a,name='x1',source=''),replace(a,name='x2',first=3,last=2),
                    replace(a,name='x3',last=True),a):
            with self.assertRaises(ValueError): split((a,bad))
        with self.assertRaises(ValueError): split((a,),gap=-1)
        self.assertEqual(split(()),())

    def test_reference(self):
        n = 0
        for values in product((0,1),repeat=12):
            dates = ((1,1),(2,3),(5,5),(6,7))
            rows = tuple(Episode(str(i),str(values[3*i]),str(values[3*i+1]),str(values[3*i+2]),*date)
                         for i,date in enumerate(dates))
            baseline = split(rows)
            self.assertEqual(baseline,independent(rows),rows)
            self.assertEqual(split(rows,cut=3,gap=0),independent(rows,cut=3,gap=0))
            occupied = {n:reason for nodes,reason in baseline for n in nodes}
            for a,b in combinations(rows,2):
                if a.source==b.source or a.batch==b.batch or a.fixture==b.fixture:
                    self.assertEqual(occupied[a.name],occupied[b.name])
            n += 1
        self.assertEqual(n,4096)
