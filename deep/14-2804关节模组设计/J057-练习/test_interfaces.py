from dataclasses import replace
from fractions import Fraction as F
from unittest import TestCase
from interfaces import CONTACTS, Observation, assess, connector_statement


class InterfaceTests(TestCase):
    good = Observation("A", 5, True, 32, True, True, None)

    def test_view_change_is_not_wire_permutation(self):
        self.assertEqual(connector_statement(CONTACTS[::-1], "paper-reverse"), "paper_labels_match")
        self.assertEqual(connector_statement(CONTACTS[::-1], "paper-front"), "label_mismatch")
        swapped = (CONTACTS[1], CONTACTS[0], *CONTACTS[2:])
        self.assertEqual(connector_statement(swapped, "paper-front"), "label_mismatch")

    def test_separate_conversion_domains(self):
        r = assess("A", self.good)
        self.assertEqual(r, {"angle": F(5, 16), "thermal": F(4), "presence": "unknown"})

    def test_bad_frame_does_not_make_thermal_bad_or_prove_unplugged(self):
        r = assess("A", replace(self.good, frame_integrity=False, presence_witness=True))
        self.assertEqual(r, {"angle": "invalid_paper_frame", "thermal": F(4),
                             "presence": "paper_present"})

    def test_missing_data_does_not_imply_physical_disconnection(self):
        r = assess("A", replace(self.good, angle_code=None, thermal_code=63))
        self.assertEqual(r, {"angle": "no_frame_evidence", "thermal": "thermal_outside_toy_domain",
                             "presence": "unknown"})

    def test_shared_reference_age_and_identity_are_separate(self):
        for patch, result in (({"event": "B"}, "wrong_event"),
                              ({"recent": False}, "stale"),
                              ({"reference_known": False}, "reference_unverified")):
            r = assess("A", replace(self.good, **patch))
            self.assertEqual(r["angle"], result)
            self.assertEqual(r["thermal"], result)

    def test_unsupported_view_refused(self):
        with self.assertRaises(ValueError):
            connector_statement(CONTACTS, "unspecified")
