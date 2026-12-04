import unittest
from dataclasses import replace
from lineage import compare,fixture,validate

class Verify(unittest.TestCase):
    def setUp(self):
        self.a,self.c,self.f=fixture()
    def test_matches_do_not_assert_quality(self):
        self.assertEqual(compare(self.a,self.f['same_config_different_run'],self.c)['comparison'],
                         'identities_match_no_quality_claim')
    def test_mechanical_swap_stale_calibration(self):
        self.assertEqual(compare(self.a,self.f['mechanical_swap_stale_zero'],self.c)['current'],
                         'incompatible_calibration')
    def test_recalibration_is_new_identity(self):
        r=compare(self.a,self.f['mechanical_swap_new_zero'],self.c)
        self.assertEqual(r['current'],'consistent_identity_only')
        self.assertEqual(r['different_fields'],['mechanism','calibration'])
        self.assertEqual(r['comparison'],'matched_identity_not_established')
    def test_no_guess_at_skin(self):
        self.assertEqual(compare(self.a,self.f['unknown_skin'],self.c)['current'],'unknown_component')
    def test_two_cards_conflict(self):
        self.assertEqual(compare(self.a,self.f['same_run_disagrees'],self.c)['comparison'],
                         'contradictory_run_card')
    def test_no_calibration_name_match(self):
        self.assertEqual(compare(self.a,self.f['untraceable_zero'],self.c)['current'],
                         'unknown_calibration_source')
    def test_ambiguous_baseline_calibration(self):
        self.assertEqual(validate(self.a,[*self.c,self.c[0]]),'conflicting_calibration_catalog')
    def test_independent_board_or_skin_change(self):
        self.assertEqual(validate(replace(self.a,skin='skin-S2'),self.c),'incompatible_calibration')
        self.assertEqual(validate(replace(self.a,electronics='board-R3'),self.c),'incompatible_calibration')
