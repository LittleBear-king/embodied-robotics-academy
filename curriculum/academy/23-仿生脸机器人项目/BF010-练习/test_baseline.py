import unittest
from baseline import stamp,review,fixture

class Gate(unittest.TestCase):
    def test_verified_scope(self):
        m,t=fixture()
        self.assertEqual(review(m,t),{'binding':'verified','return_checks':{
            'cheek':'unknown','lip_side':'neutral','neck_roll':'not_in_scope'}})
    def test_byte_change_detected_by_canonical_digest(self):
        m,t=fixture(); t['events'][-1]['seen']['lip_side']=5
        self.assertEqual(review(m,t)['binding'],'lineage_mismatch')
    def test_regenerating_digest_does_not_approve_axis(self):
        m,t=fixture(); t['events'][-1]['target']['neck_roll']=1
        m['trace_sha256']=stamp(t)
        self.assertEqual(review(m,t)['binding'],'target_outside_scope')
    def test_reversed_timeline(self):
        m,t=fixture(); t['events'].reverse();m['trace_sha256']=stamp(t)
        self.assertEqual(review(m,t)['binding'],'time_invalid')
    def test_hash_does_not_establish_physical_neutral(self):
        m,t=fixture(); t['events'][-1]['seen']['lip_side']=5;m['trace_sha256']=stamp(t)
        self.assertEqual(review(m,t)['return_checks']['lip_side'],'not_neutral')
