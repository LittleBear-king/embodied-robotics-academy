import unittest
from vector import Layout,inspect,make
class Vector(unittest.TestCase):
    l=Layout(0x20000000,0x20001000,0x08000100,0x08000400)
    def test_valid_exclusive_ram_end_rule(self):
        self.assertEqual(inspect(make(0x20001000,0x08000101),0,self.l),((0x20001000,0x08000101,0x08000100),set()))
    def test_entry_end(self):
        self.assertEqual(inspect(make(0x20000008,0x08000401),0,self.l)[1],{'entry-range'})
    def test_two_issues(self):
        self.assertEqual(inspect(make(0x20000004,0x08000100),0,self.l)[1],{'stack-alignment','instruction-state'})
    def test_stack_empty(self):
        self.assertEqual(inspect(make(0x20000000,0x08000101),0,self.l)[1],{'stack-range'})
    def test_offset_and_truncation(self):
        self.assertFalse(inspect(b'AB'+make(0x20001000,0x08000101),2,self.l)[1])
        self.assertEqual(inspect(b'AB'+b'1234567',2,self.l),(None,{'truncated'}))
    def test_invalid_layout(self):
        with self.assertRaises(ValueError): inspect(b'',-1,self.l)
if __name__=='__main__': unittest.main()
