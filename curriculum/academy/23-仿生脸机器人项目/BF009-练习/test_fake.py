import unittest
from fake import Fake, Request, Observation, decide, fixture

class Workshop(unittest.TestCase):
    def test_fake_acceptance_uses_multiple_paths(self):
        r=fixture()
        self.assertEqual(r['moves']['ending_at_6'],'target_observed')
        self.assertEqual(r['ack_only']['ending_at_6'],'not_observed_at_target')
        self.assertEqual(r['silence']['ending_at_6'],'unknown')
        self.assertEqual(r['drop_ack']['ending_at_6'],'unknown')
    def test_window_boundary(self):
        r=fixture()['delayed']
        self.assertEqual((r['ending_at_4'], r['ending_at_6']),('not_observed_at_target','target_observed'))
    def test_expired_never_creates_subject(self):
        f=Fake('moves'); r=Request('k',9,5)
        self.assertEqual(f.issue(r,5),'expired')
        self.assertIsNone(f.observe(5))
    def test_ambiguous_same_time(self):
        r=Request('current',7,10)
        self.assertEqual(decide('accepted',[Observation('current',2,0),Observation('current',2,7)],r,(1,3)),'unknown')
    def test_wrong_run_and_stale(self):
        r=Request('current',7,10)
        self.assertEqual(decide('accepted',[Observation('other',2,7),Observation('current',0,7)],r,(1,3)),'unknown')
    def test_busy_does_not_replace(self):
        f=Fake('moves')
        f.issue(Request('accepted',7,10),0)
        self.assertEqual(f.issue(Request('busy',9,10),0),'busy')
        self.assertEqual(f.observe(2).identity,'accepted')
