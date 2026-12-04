import unittest
from queue_lab import trial,describe

class Lab(unittest.TestCase):
    def test_common_inputs(self):
        self.assertEqual([trial(p)['produced'] for p in ('fifo','latest')],[10,10])
    def test_zero_loss_fifo(self):
        self.assertEqual([e['origin'] for e in trial('fifo')['served']],list(range(0,100,10)))
    def test_worst_fifo(self):
        self.assertEqual(describe(trial('fifo'))['completion_age_max'],210)
    def test_latest_ties(self):
        self.assertEqual([e['origin'] for e in trial('latest')['served']],[0,30,60,90])
    def test_counts(self):
        for p in ('fifo','latest'):
            for ttl in (None,0,20):
                r=trial(p,ttl=ttl)
                self.assertEqual(r['produced'],r['replaced']+r['expired']+len(r['served']))
    def test_threshold(self):
        self.assertEqual([e['origin'] for e in trial('fifo',ttl=20)['served']], [0,10])
    def test_peak(self):
        self.assertEqual([trial(p)['peak'] for p in ('fifo','latest')],[7,1])
    def test_age_is_not_dispatch(self):
        self.assertTrue(all(e['done']-e['dispatch']==30 for e in trial('latest')['served']))
if __name__=='__main__':
    unittest.main()
