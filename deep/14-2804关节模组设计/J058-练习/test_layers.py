from dataclasses import replace
from unittest import TestCase
from layers import BASE, SYMBOL, audit, rect


class LayersTest(TestCase):
    def test_nominal_and_independent_nesting(self):
        self.assertEqual(set(audit(SYMBOL, BASE).values()), {True})
        a = BASE[0]
        self.assertEqual(a.copper.edges(), (-7, -3, -2, 2))
        self.assertEqual(a.opening.edges(), (-8, -2, -3, 3))
        self.assertEqual(a.paste.edges(), (-6, -4, -1, 1))

    def test_matching_identifiers_do_not_detect_mirror(self):
        a, b = BASE
        r = audit(SYMBOL, (replace(a, copper=b.copper, opening=b.opening, paste=b.paste),
                           replace(b, copper=a.copper, opening=a.opening, paste=a.paste)))
        self.assertTrue(r["identity"])
        self.assertTrue(r["paste_within_copper"])
        self.assertFalse(r["positions"])

    def test_paste_error_can_leave_other_checks_true(self):
        a, b = BASE
        r = audit(SYMBOL, (replace(a, paste=rect(-4, 4, 4)), b))
        self.assertFalse(r["paste_within_copper"])
        self.assertTrue(r["opening_contains_copper"])
        self.assertTrue(r["positions"])

    def test_opening_error_is_distinct_from_paste_error(self):
        a, b = BASE
        r = audit(SYMBOL, (replace(a, opening=rect(-5, 2, 2)), b))
        self.assertFalse(r["opening_contains_copper"])
        self.assertTrue(r["paste_within_copper"])

    def test_role_and_duplicate_key_independently_rejected(self):
        self.assertFalse(audit({"1": "FICT_BETA", "2": "FICT_ALPHA"}, BASE)["identity"])
        self.assertFalse(audit(SYMBOL, BASE + BASE)["identity"])

    def test_unknown_view_rejected(self):
        with self.assertRaises(ValueError):
            audit(SYMBOL, BASE, view="unknown")
