import unittest
from ledger import Ledger,Reply,table
class Tests(unittest.TestCase):
    def test_complete_by_actual(self):
        l=Ledger(5,4)
        for n in (2,1,2):l.apply(l.remaining,Reply('data',n,b'z'*(4*n)))
        self.assertEqual((l.received,l.remaining,l.state),(5,0,'complete'))
    def test_wait_does_not_consume(self):
        l=Ledger(5,4);l.apply(5,Reply('data',2,b'a'*8));l.apply(3,Reply('wait'))
        self.assertEqual((l.remaining,l.payload,l.state),(3,b'a'*8,'collecting'))
    def test_fault_preserves_prefix(self):
        l=Ledger(5,4);l.apply(5,Reply('data',1,b'a'*4));l.apply(4,Reply('fault'))
        self.assertEqual((l.received,l.remaining,l.state),(1,4,'faulted'))
        with self.assertRaises(ValueError):l.apply(4,Reply('data',4,b'a'*16))
    def test_end_distinct(self):
        l=Ledger(2,4);l.apply(2,Reply('end'))
        self.assertEqual(l.state,'ended-incomplete')
    def test_bad_input_no_mutation(self):
        l=Ledger(2,4)
        for r in (Reply('data',3,b'z'*12),Reply('data',2,b'z'*4),Reply('wait',1,b'a'*4)):
            with self.assertRaises(ValueError):l.apply(2,r)
        self.assertEqual(l.payload,b'')
    def test_table(self):self.assertEqual(len(list(table())),9)
if __name__=='__main__':unittest.main()
