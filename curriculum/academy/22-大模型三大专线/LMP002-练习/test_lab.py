import unittest
from lab import measure, cases
class MetricsTest(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(list(measure()['us'].values()),[2000,4000,12000,13000,13000])
    def test_header_without_model(self):
        self.assertEqual(list(cases()['empty']['us'].values()),[2000,4000,None,None,None])
    def test_heartbeat_masks_no_speedup(self):
        a,b=measure(role_at=9000)['us'],cases()['heartbeat']['us']
        self.assertEqual((a['body'],b['body'],a['token'],b['token']),(9000,3000,12000,12000))
    def test_buffering(self):
        self.assertEqual((cases()['batch3']['us']['printable'],cases()['batch3']['us']['token']),(37000,12000))
    def test_cancel(self):
        self.assertIsNone(cases()['cancel']['us']['content_frame'])
        self.assertEqual(cases()['cancel']['us']['token'],12000)
    def test_utf8(self):
        a=cases()['utf8']['us']
        self.assertEqual((a['content_frame'],a['printable']),(13000,37000))
    def test_space(self):
        self.assertEqual(cases()['space']['us']['printable'],25000)
    def test_out_of_order_role(self):
        self.assertEqual(cases()['late_role']['us']['body'],13000)
    def test_equal_boundary(self):
        self.assertIsNone(measure(fail_at=12000)['us']['token'])
    def test_bad_inputs(self):
        for args in ({'batch':0},{'new_step':0},{'fail_at':-1},{'stop_after':-1}):
            with self.assertRaises(ValueError): measure(**args)
if __name__=='__main__': unittest.main()
