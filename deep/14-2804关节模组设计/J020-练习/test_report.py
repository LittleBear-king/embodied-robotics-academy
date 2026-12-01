import csv
import io
import unittest
from fractions import Fraction as F

from report import load, build, RAW

class ReportTests(unittest.TestCase):
    def test_exact_temperature_strata_and_holdout(self):
        report = build(load(RAW.read_text()))
        self.assertEqual(report["warm"]["coeff"], (F(".24"), F("-.012"), F(".06")))
        self.assertEqual(report["cold"]["coeff"], (F(".28"), F("-.01"), F(".04")))
        self.assertEqual(report["warm"]["temperature_extent"], (F(47), F(49)))
        self.assertEqual(report["warm"]["holdout_error"], {"W5": F(".01")})

    def test_alias_and_no_hotspot_inference(self):
        report = build(load(RAW.read_text()))
        self.assertEqual(report["warm"]["unidentifiable"], ("offset_vs_coulomb", "winding_temperature", "zero_or_negative_speed"))
        self.assertEqual(report["warm"]["fit_ids"], ("W1", "W2", "W3", "W4"))

    def test_wrong_temperature_label(self):
        with self.assertRaisesRegex(ValueError, "temperature"):
            load(RAW.read_text().replace("W1,warm,fit,47", "W1,warm,fit,31"))

    def test_invalid_reference_plane(self):
        with self.assertRaisesRegex(ValueError, "reference"):
            load(RAW.read_text().replace("joint", "rotor", 1))

    def test_rank_deficient_current_speed(self):
        rows = list(csv.DictReader(io.StringIO(RAW.read_text())))
        for row in rows:
            row["omega_rad_s"] = str(int(row["current_axis_a"]) + 3)
        from report import parse
        with self.assertRaisesRegex(ValueError, "rank"):
            build(parse(rows))

    def test_fit_does_not_use_holdout(self):
        raw = RAW.read_text()
        changed = raw.replace("W5,warm,holdout,49,2,7,0.466,joint", "W5,warm,holdout,49,2,7,0.566,joint")
        self.assertNotEqual(raw, changed)
        a, b = (build(load(t))["warm"] for t in (raw, changed))
        self.assertEqual(a["coeff"], b["coeff"])
        self.assertNotEqual(a["holdout_error"], b["holdout_error"])

if __name__ == "__main__":
    unittest.main()
