import unittest
from xrun import Model,table
class Tests(unittest.TestCase):
    def test_empty_is_not_fault(self):
        p=Model('play',6,3);self.assertEqual(p.hw(3),3);self.assertEqual(p.state,'running')
        self.assertEqual(p.hw(1),0);self.assertEqual(p.state,'underrun')
    def test_full_is_not_fault(self):
        c=Model('capture',6,3);self.assertEqual(c.hw(3),3);self.assertEqual(c.state,'running')
        self.assertEqual(c.hw(1),0);self.assertEqual(c.state,'overrun')
    def test_direction_separate(self):
        p,c=Model('play',6,1),Model('capture',6,5)
        self.assertEqual((p.hw(3),c.hw(3)),(1,1))
        self.assertEqual((p.used,c.used,p.state,c.state),(0,6,'underrun','overrun'))
    def test_application_short_different(self):
        p,c=Model('play',6,5),Model('capture',6,1)
        self.assertEqual((p.operator(3),c.operator(3)),(1,1))
        self.assertEqual((p.state,c.state,p.short,c.short),('running','running',0,0))
    def test_restart_keeps_event_accounting(self):
        p=Model('play',6,1);p.hw(4)
        with self.assertRaises(ValueError):p.hw(1)
        p.new_epoch(3);p.hw(2)
        self.assertEqual((p.epoch,p.offered,p.processed,p.short),(1,6,3,3))
    def test_ratio_is_frames_not_count_of_faults(self):
        c=Model('capture',6,5);c.hw(6)
        self.assertEqual((c.offered,c.processed,c.short),(6,1,5))
    def test_table(self):self.assertEqual(len(list(table())),11)
if __name__=='__main__':unittest.main()
