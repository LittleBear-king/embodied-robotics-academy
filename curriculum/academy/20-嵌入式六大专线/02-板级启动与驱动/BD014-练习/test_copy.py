from itertools import product
import unittest
from sample_copy import Markers, picture

SOURCE=bytes((2,9,0,4,7,3,8,1))
BEFORE=bytes((99,)*8)

class Sample(unittest.TestCase):
    def test_paper_example(self):
        out=picture(Markers(12,42,45),SOURCE,BEFORE)
        self.assertEqual(out,bytes((99,99,0,4,7,99,99,99)))
        self.assertEqual(BEFORE,bytes((99,)*8))

    def test_grid(self):
        for source,start,end in product(range(9,20),range(39,50),range(39,50)):
            cells=list(range(start,end))
            dst_ok=40<=start<=end<=48
            src_cells=list(range(source,source+len(cells)))
            src_ok=10<=source<=18 and set(src_cells)<=set(range(10,18))
            spec=Markers(source,start,end)
            if not(dst_ok and src_ok):
                with self.assertRaises(ValueError):
                    picture(spec,SOURCE,BEFORE)
            else:
                lookup=dict(zip(cells,src_cells))
                oracle=bytes(SOURCE[lookup[i]-10] if i in lookup else 99
                             for i in range(40,48))
                self.assertEqual(picture(spec,SOURCE,BEFORE),oracle)

    def test_binding_and_endpoints(self):
        self.assertEqual(picture(Markers(18,48,48),SOURCE,BEFORE),BEFORE)
        self.assertEqual(picture(Markers(17,47,48),SOURCE,BEFORE),bytes((99,)*7+(1,)))
        for markers in (Markers(18,47,48),Markers(12,48,47),Markers(12,39,41),
                        Markers(12,40,True)):
            with self.assertRaises(ValueError):
                picture(markers,SOURCE,BEFORE)

    def test_invalid_array_types_and_scope(self):
        for source,dest in ((SOURCE[:-1],BEFORE),(SOURCE,BEFORE[:-1]),
                            (bytearray(SOURCE),BEFORE)):
            with self.assertRaises(ValueError):
                picture(Markers(10,40,41),source,dest)
