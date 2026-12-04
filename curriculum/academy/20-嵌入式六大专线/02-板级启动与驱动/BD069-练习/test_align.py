import itertools
import unittest
from fractions import Fraction as F
from align import map_interval, compare

class TestAlign(unittest.TestCase):
    def test_known_skew_and_tolerance(self):
        marks = (('x',0,(100,102)),('y',10,(120,122)))
        self.assertEqual(map_interval(marks,(4,6)), (F(108),F(114)))
        self.assertEqual(compare(marks,(4,6),(110,111),2), ((F(-3),F(4)),'uncertain'))
        self.assertEqual(compare(marks,(4,6),(110,111),4), ((F(-3),F(4)),'within'))
        self.assertEqual(compare(marks,(4,6),(118,119),3), ((F(-11),F(-4)),'outside'))

    def test_independent_tick_paths(self):
        checked = 0
        for span in range(2,9):
            for lower in range(-1,2):
                for width0,width1 in itertools.product(range(3),repeat=2):
                    left=(lower, lower+width0)
                    right=(lower+6,lower+6+width1)
                    anchors=(('left',0,left),('right',span,right))
                    for lo in range(span+1):
                        for hi in range(lo,span+1):
                            reachable=[]
                            for p,q in itertools.product(range(left[0],left[1]+1),
                                                         range(right[0],right[1]+1)):
                                path=[F(p)]
                                for _ in range(span):
                                    path.append(path[-1]+F(q-p,span))
                                reachable.extend(path[lo:hi+1])
                            self.assertEqual(map_interval(anchors,(lo,hi)),(min(reachable),max(reachable)))
                            checked+=1
        self.assertEqual(checked,4347)

    def test_nonidentifiable_and_validation(self):
        for markers,query in (
            ((('same',0,(1,1)),('same',4,(5,5))),(1,1)),
            ((('x',0,(1,1)),('y',0,(5,5))),(1,1)),
            ((('x',0,(1,5)),('y',4,(5,8))),(1,1)),
            ((('x',0,(1,1)),('y',4,(5,5))),(1,5)),
            ((('x',0,(1,1)),('y',4,(5,5))),(2,1)),
        ):
            with self.assertRaises(ValueError):
                map_interval(markers,query)
        anchors=(('x',0,(1,1)),('y',4,(5,5)))
        with self.assertRaises(ValueError):
            compare(anchors,(1,1),(2,2),-1)

    def test_closed_boundaries(self):
        a=(('x',0,(10,10)),('y',4,(18,18)))
        self.assertEqual(compare(a,(2,2),(15,15),1), ((F(-1),F(-1)),'within'))
        self.assertEqual(compare(a,(2,2),(15,15),0), ((F(-1),F(-1)),'outside'))
        self.assertEqual(compare(a,(2,3),(15,15),0), ((F(-1),F(1)),'uncertain'))
