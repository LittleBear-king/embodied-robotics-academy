import unittest
from dataclasses import replace
from identity import assess, fixture
class Audit(unittest.TestCase):
    def test_six_scenarios(self):
        self.assertEqual({k:assess(*r) for k,r in fixture().items()},
            {'checked_same':'identity_match_function_untested','same_source_wrong_profile':'published_artifact_mismatch',
             'write_said_ok_old_active':'active_image_mismatch','staging_known_active_unknown':'active_image_unknown',
             'wrong_board':'hardware_mismatch','boot_missing_card':'unknown_station_identity'})
    def test_end_to_end_new_readout_not_lie_from_status(self):
        b,expected,station=fixture()['write_said_ok_old_active']
        self.assertEqual(assess(b,expected,replace(station,programm_ok=False)),
                         assess(b,expected,station))
    def test_boot_slot_still_required(self):
        b,expected,station=fixture()['checked_same']
        self.assertEqual(assess(b,expected,replace(station,active_slot=None)),'unknown_station_identity')
    def test_staging_does_not_fill_active(self):
        b,expected,station=fixture()['staging_known_active_unknown']
        self.assertEqual(assess(b,expected,replace(station,staging_image=None)),'active_image_unknown')
