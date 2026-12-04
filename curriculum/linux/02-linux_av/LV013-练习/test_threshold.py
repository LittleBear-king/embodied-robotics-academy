import unittest
from threshold import Playback,table
class Tests(unittest.TestCase):
    def test_at_threshold(self):
        p=Playback(8,6,4)
        p.write(4);self.assertEqual(p.advance(1),(0,'not-running'))
        p.write(2);self.assertEqual((p.state,p.used),('running',6))
    def test_unreachable_needs_manual(self):
        p=Playback(8,9,4)
        self.assertEqual(p.write(20),8)
        self.assertEqual(p.state,'prepared')
        p.start();self.assertEqual(p.state,'running')
    def test_actual_accepted_controls(self):
        p=Playback(8,8,4)
        self.assertEqual(p.write(20),8)
        self.assertEqual((p.state,p.used),('running',8))
    def test_hint_not_start(self):
        p=Playback(8,6,4)
        self.assertTrue(p.ready_hint)
        p.write(6);self.assertFalse(p.ready_hint)
        p.advance(2);self.assertTrue(p.ready_hint)
    def test_underflow_failed(self):
        p=Playback(8,2,4)
        p.write(2);self.assertEqual(p.advance(3),(2,'underrun'))
        self.assertFalse(p.ready_hint)
        with self.assertRaises(ValueError):p.write(2)
    def test_period_not_part_of_this_model(self):
        p=Playback(8,6,3);p.write(5);p.write(1)
        self.assertEqual(p.advance(1),(1,'none'))
    def test_table_rows(self):self.assertEqual(len(list(table())),12)
if __name__=='__main__':unittest.main()
