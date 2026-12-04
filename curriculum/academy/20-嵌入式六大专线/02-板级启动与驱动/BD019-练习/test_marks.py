from itertools import permutations,product
import unittest
from marks import Mark, read

def m(seq,tag,complete=True,run="this-paper",build="model-1"):
    return Mark(run,build,seq,tag,complete)

class Trail(unittest.TestCase):
    def test_presence(self):
        rows=(m(1,"enter"),m(2,"prepared"),m(3,"handed"))
        for bits in product((False,True),repeat=3):
            n=next((i for i,b in enumerate(bits) if not b),3)
            self.assertEqual(read([row for row,b in zip(rows,bits) if b]),
                (tuple(r.stage for r in rows[:n]),
                 tuple(i for i,b in enumerate(bits,1) if b and i>n),()))

    def test_order_and_old(self):
        rows=(m(1,"enter"),m(2,"prepared"),m(3,"handed"))
        for p in permutations(rows):
            self.assertEqual(read((*p,*p,m(2,"handed",run="old"))),
                             (("enter","prepared","handed"),(),()))
        self.assertEqual(read((m(1,"enter",build="old"),m(2,"prepared"))),
                         ((),(2,),()))

    def test_partial(self):
        self.assertEqual(read((m(1,"enter"),m(2,"prepared",False),m(3,"handed"))),
                         (("enter",),(3,),(2,)))
        self.assertEqual(read((m(1,"enter"),m(2,"prepared",False),m(2,"prepared"))),
                         (("enter","prepared"),(),(2,)))

    def test_invalid(self):
        for rows in ((m(0,"enter"),),(m(2,"handed"),),(m(True,"enter"),),
                     (m(1,"enter",1),)):
            with self.assertRaises(ValueError):
                read(rows)
