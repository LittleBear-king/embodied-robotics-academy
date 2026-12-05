from itertools import product
from fractions import Fraction as F
from unittest import TestCase
from model import adjacent, summary, compare_temperature, load


class Classroom(TestCase):
    def test_named(self):
        s={k:summary(list(enumerate(v))) for k,v in load()['signals'].items()}
        self.assertEqual((s['constant']['mean'],s['constant']['end'],s['constant']['center2']),(2,8,0))
        self.assertEqual((s['constant']['scales'][1]['square'],s['slope']['mean'],s['slope']['center2'],s['slope']['end']),(0,F(3,2),F(5,4),6))
        self.assertEqual([s['slope']['scales'][m]['square'] for m in (1,2,3)],[F(1,2),2,None])
        a,b=s['alternating'],s['clustered']
        self.assertEqual([a[x] for x in ('mean','center2','end')],[b[x] for x in ('mean','center2','end')])
        self.assertEqual((a['peak'], b['peak']),(2,4))
        self.assertEqual([a['scales'][m]['square'] for m in (1,2)],[8,0])
        self.assertEqual([b['scales'][m]['square'] for m in (1,2)],[F(8,3),8])
        self.assertEqual(s['tail']['scales'][2],dict(used=4,pairs=1,square=8))
        self.assertEqual((s['tail']['mean'],s['tail']['peak']),(F(9,5),9))

    def test_independent_integer_oracle(self):
        for length in range(1,7):
            for seq in product((-1,0,1),repeat=length):
                report=summary(list(enumerate(seq)))
                self.assertEqual(report['peak'],max(abs(sum(seq[:i])) for i in range(1,length+1)))
                for m in range(1,5):
                    starts=range(0,length-2*m+1,m)
                    nums=[sum(seq[i+j+m]-seq[i+j] for j in range(m))**2 for i in starts]
                    expected=F(sum(nums),2*m*m*len(nums)) if nums else None
                    self.assertEqual(adjacent(seq,m)['square'],expected)
                    self.assertEqual(adjacent([5-x for x in seq],m)['square'],expected)

    def test_grid(self):
        for rows in ([],[(None,1)],[(0,None)],[(0,2),(2,2)],[(0,2),(0,2)],[(1,2),(0,2)]):
            self.assertEqual(summary(rows),{'state':'unknown_grid'})

    def test_temperatures(self):
        t=load()['temperatures']
        self.assertEqual(compare_temperature(t['balanced']), {'state':'same_contrast','deltas':[4,4]})
        self.assertEqual(compare_temperature(t['opposed']), {'state':'conflicting_contrasts','deltas':[4,-4]})
        self.assertEqual(compare_temperature(t['one_order']), {'state':'unknown_design'})
        for runs in ([[[20,1],[30,5]]], [[[20,1],[30,5]],[[30,7],[None,3]]],
                     [[[20,1],[30,5]],[[30,7],[21,3]]]):
            self.assertEqual(compare_temperature(runs), {'state':'unknown_design'})
