import unittest
from 所有权状态表 import A,B,Register,exhaustive
class Audit(unittest.TestCase):
    def test_debug_consumer_erases_event(self):
        r=Register(A)
        self.assertEqual(r.read(True),A)
        self.assertEqual(r.read(True),0)
    def test_exact_mask_preserves_other_events(self):
        r=Register(A); r.event(B); r.acknowledge(A)
        self.assertEqual(r.read(),B)
    def test_read_modify_write_erases_unowned_bit(self):
        r=Register(A|B)
        r.acknowledge(r.read()|A)
        self.assertEqual(r.read(),0)
    def test_reasserted_same_bit_loses_count(self):
        r=Register(A);r.event(A);r.acknowledge(A)
        self.assertEqual(r.read(),0)
    def test_reserved_bit_stays_absent(self):
        r=Register();r.event(4);r.acknowledge(0,4)
        self.assertEqual(r.read(),0)
    def test_simultaneous_priority_changes_result(self):
        for wins,expected in [(False,0),(True,A)]:
            r=Register(A);r.acknowledge(A,A,wins)
            self.assertEqual(r.read(),expected)
    def test_full_table(self):
        rows=list(exhaustive());self.assertEqual(len(rows),128)
        for old,mask,arrival,wins,end in rows:
            for bit in (A,B):
                o,c,a=(bool(x&bit) for x in (old,mask,arrival))
                self.assertEqual(bool(end&bit),(a or (o and not c)) if wins else ((o or a) and not c))
if __name__=='__main__':unittest.main()
