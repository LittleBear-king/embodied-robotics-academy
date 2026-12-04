import unittest
from lab import *
class Ledger(unittest.TestCase):
    def test_hand_example(self):
        a=model(16,4,2,32,3,100)
        self.assertEqual((a["parameters"],a["raw_bytes"]),(8624,17248))
    def test_grouped_qk_shape(self):
        a=model(16,4,2,32,3,100)["per_layer"]
        self.assertEqual((a["q"]["shape"],a["k"]["shape"]),((16,16),(8,16)))
    def test_tying(self):
        self.assertEqual(model(16,4,2,32,3,100,False)["parameters"]-8624,1600)
    def test_gating(self):
        self.assertEqual(8624-model(16,4,2,32,3,100,gated=False)["parameters"],1536)
    def test_linear_depth(self):
        self.assertEqual(model(16,4,2,32,4,100)["parameters"]-8624,2336)
    def test_packed_rounding_per_tensor(self):
        self.assertEqual(model(1,1,1,1,1,1,bits=4)["raw_bytes"],11)
    def test_invalid_heads(self):
        with self.assertRaises(ValueError):model(16,4,3,32,3,100)
if __name__=="__main__":unittest.main()
