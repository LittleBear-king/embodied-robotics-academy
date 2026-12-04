import unittest
from lab import *
class CacheLedger(unittest.TestCase):
    def test_grouped(self): self.assertEqual(ledger([Layer(8,2,64,64,2,2)]*4,1024)["logical"],2097152)
    def test_full(self): self.assertEqual(ledger([Layer(8,8,64,64,2,2)]*4,1024)["logical"],8388608)
    def test_bytes_independent(self):
        self.assertEqual(ledger([Layer(8,2,64,32,2,1)],3)["logical"],960)
    def test_equal_kv_different_q(self):
        self.assertEqual(ledger([Layer(8,2,64,64,2,2)],56),ledger([Layer(16,2,64,64,2,2)],56))
    def test_replication(self):
        o=ledger([Layer(8,2,64,64,2,2,2)],3)
        self.assertEqual(o["replicated"],2*o["logical"])
    def test_zero(self):self.assertEqual(ledger([Layer(4,4,32,32,1,1)],0)["logical"],0)
    def test_invalid(self):
        with self.assertRaises(ValueError):ledger([Layer(8,3,64,64,2,2)],3)
if __name__=="__main__":unittest.main()
