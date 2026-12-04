import unittest
from exposure import generate,metrics,accept,wrap,scene
class Timing(unittest.TestCase):
    def setUp(self): self.r=generate()
    def test_count(self): self.assertEqual(len(self.r),48)
    def test_wrap(self): self.assertEqual(wrap(-179-179),2)
    def test_delay(self):
        m=metrics(self.r[0]); self.assertEqual((m['transport_ms'],m['processing_ms'],m['age_ms']),(14,120,134))
    def test_wrong_clock(self):
        with self.assertRaises(ValueError): metrics(dict(self.r[0],arrival_ns=0))
    def test_constant(self):
        row=dict(self.r[0],arrival_ns=self.r[0]['capture_ns'])
        self.assertAlmostEqual(metrics(row)['arrival_error_deg'],0)
    def test_sign(self): self.assertLess(metrics(self.r[1])['arrival_error_deg'],0)
    def test_expired(self): self.assertEqual(dict(accept(self.r))[0],'expired')
    def test_rollback(self): self.assertEqual(dict(accept(self.r,200))[0],'not_newer')
    def test_fresh_order(self):
        order=[i for i,s in accept(self.r) if s=='accepted']
        self.assertEqual(order,sorted(set(order)))
    def test_boundary(self):
        r=self.r[1];m=metrics(r);self.assertEqual(dict(accept([r],m['age_ms']))[1],'accepted')
    def test_half_turn(self): self.assertEqual(wrap(180),-180)
if __name__=='__main__': unittest.main()
