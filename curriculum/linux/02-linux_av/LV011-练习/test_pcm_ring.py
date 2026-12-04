import unittest
from pcm_ring import Ring,table
class Tests(unittest.TestCase):
    def test_playback_short_write_without_xrun(self):
        q=Ring('playback',8,2)
        self.assertEqual(q.app(12),8)
        self.assertEqual(q.state,'prepared')
    def test_playback_empty_before_shortfall(self):
        q=Ring('playback',8,2)
        q.app(4);q.start()
        self.assertEqual(q.hardware(4),(4,'ok'))
        self.assertEqual(q.hardware(1),(0,'underrun'))
    def test_capture_full_before_overrun(self):
        q=Ring('capture',8,2);q.start()
        self.assertEqual(q.hardware(8),(8,'ok'))
        self.assertEqual(q.hardware(1),(0,'overrun'))
    def test_capture_app_short(self):
        q=Ring('capture',8,2);q.start();q.hardware(2)
        self.assertEqual(q.app(3),2)
        self.assertEqual(q.state,'running')
    def test_recovery_epoch_and_gap(self):
        q=Ring('playback',8,2);q.start();q.hardware(1)
        with self.assertRaises(ValueError):q.app(3)
        q.recover()
        self.assertEqual((q.state,q.used,q.epoch),('prepared',0,1))
    def test_invalid_contract(self):
        with self.assertRaises(ValueError):Ring('capture',2,4)
        with self.assertRaises(ValueError):Ring('playback',8,2).hardware(1)
    def test_trace_counts(self):self.assertEqual(len(list(table())),12)
if __name__=='__main__':unittest.main()
