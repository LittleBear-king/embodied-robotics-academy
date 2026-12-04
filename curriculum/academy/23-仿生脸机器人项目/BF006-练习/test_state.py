import unittest
from dataclasses import replace
from state import assess,cases

class Review(unittest.TestCase):
    def test_cases(self):
        expected={'good':'fresh_agrees','refresh_without_new_sample':'stale',
                  'cache_resent':'stale','future_sample':'impossible_order',
                  'other_clock':'untrusted_basis','no_surface':'missing',
                  'fresh_miss':'fresh_disagrees'}
        for name,state in expected.items():
            self.assertEqual(assess(cases()[name])['surface'],state,name)
    def test_recreated_readings(self):
        for name in ('unchanged_number_wrong_run','slot_recreated'):
            self.assertEqual(assess(cases()[name])['axis'],'wrong_run')
    def test_age_uses_capture_not_receipt(self):
        good=cases()['good']
        self.assertEqual(assess(replace(good,now=86))['surface'],'fresh_agrees')
        self.assertEqual(assess(replace(good,now=87))['surface'],'stale')
    def test_command_does_not_fill_measurement(self):
        good=cases()['good']
        out=assess(replace(good,encoder=None,optical=None))
        self.assertEqual(out['target_only'],2)
        self.assertFalse(out['current_observation_agrees'])
    def test_only_both_evidence(self):
        self.assertTrue(assess(cases()['good'])['current_observation_agrees'])
        self.assertFalse(any(assess(x)['current_observation_agrees'] for k,x in cases().items() if k!='good'))
