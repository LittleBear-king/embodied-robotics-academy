import unittest
from lab import account,cases,union
class Test(unittest.TestCase):
    def test_serial(self):
        a=cases()['serial']
        self.assertEqual([a['prefill']['per_active_s'],a['decode']['per_active_s']],[3000,200])
        self.assertAlmostEqual(a['output_per_elapsed_s'],4000/30)
    def test_overlap_union(self):
        a=cases()['overlap']
        self.assertEqual((a['prefill']['active_ms'],a['decode']['active_ms'],a['shared_busy_ms']),(10,20,30))
        self.assertEqual([a['prefill']['per_active_s'],a['decode']['per_active_s']],[3900,350])
    def test_cache(self):
        self.assertEqual(cases()['cache']['prefill']['tokens'],12)
    def test_empty(self):
        a=cases()
        self.assertIsNone(a['empty']['output_per_elapsed_s'])
        self.assertIsNone(a['no_output']['decode']['per_active_s'])
        self.assertEqual(a['no_output']['output_per_elapsed_s'],0)
    def test_invalid(self):
        r=('x','decode',0,1,1)
        for rows in ([r,r],[('x','decode',1,1,1)],[('x','wrong',0,1,1)],[('x','decode',0,1,0)]):
            with self.assertRaises(ValueError): account(rows)
    def test_nested(self):
        self.assertEqual(union([(3,9),(4,6),(5,8),(17,19)]),8)
