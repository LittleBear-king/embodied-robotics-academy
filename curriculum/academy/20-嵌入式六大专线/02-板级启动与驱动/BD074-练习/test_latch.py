import itertools
import unittest
from latch import Event, collect


class TestLatch(unittest.TestCase):
    def test_tail_and_first_independently(self):
        n=0
        for size in range(7):
            for flags in itertools.product((False,True),repeat=size):
                present=tuple(Event('E',i,is_error,100-i) for i,is_error in enumerate(flags))
                earliest=next((i for i, f in enumerate(flags) if f),None)
                for capacity in range(4):
                    first,tail,drops,unique=collect('E',capacity,present)
                    self.assertEqual(first,present[earliest] if earliest is not None else None)
                    self.assertEqual(tail, tuple(x for x in present if x.seq >= size-capacity))
                    self.assertEqual((drops,unique),(max(0,size-capacity),size))
                    n+=1
        self.assertEqual(n,508)

    def test_duplicates_scope_and_opposite_times(self):
        valid=(Event('E',0,False,0),Event('E',1,True,17),Event('E',2,True,1))
        self.assertEqual(collect('E',1,(Event('old',0,True,0),*valid,valid[1])),
                         (valid[1],(valid[2],),2,3))
        self.assertEqual(collect('new',1,valid),(None,(),0,0))

    def test_no_prefix_claim_and_zero_tail(self):
        late=Event('E',777,True,55)
        self.assertEqual(collect('E',0,(late,)),(late,(),1,1))
        self.assertEqual(collect('E',3,()),(None,(),0,0))

    def test_malformed_or_unresolved_order(self):
        e=Event('E',2,True,1)
        for stream in ((e,Event('E',1,False,3)),(e,Event('E',2,False,2)),
                       (Event('E',True,False,0),)):
            with self.assertRaises(ValueError):
                collect('E',2,stream)
