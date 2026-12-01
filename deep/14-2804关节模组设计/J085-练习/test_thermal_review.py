import unittest
from fixtures import CSV
from thermal_review import read


class WindowEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.r=read(CSV)

    def test_paper_qualified_is_not_rating(self):
        row=self.r["natural_ok"]
        self.assertEqual(row["status"],"paper_window_qualified")
        self.assertAlmostEqual(row["case_upper_c"],35.48,12)
        self.assertAlmostEqual(row["inner_upper_c"],46.8,12)
        self.assertAlmostEqual(row["inner_slope_peak"],.03,12)
        self.assertTrue(all(not x["physical_rating"] and not x["release_approval"] for x in self.r.values()))

    def test_hidden_node_and_crossed_uncertainty(self):
        self.assertEqual(self.r["hidden_node"]["status"],"paper_not_plateau")
        self.assertEqual(self.r["near_limit"]["status"],"paper_limit_not_resolved")
        self.assertGreater(self.r["near_limit"]["inner_upper_c"],50)

    def test_cooling_is_a_condition_not_a_result_parameter(self):
        self.assertEqual(self.r["cooled_high"]["status"],"paper_window_qualified")
        self.assertEqual(self.r["cooled_high"]["cooling"],"forced")
        self.assertEqual(self.r["hidden_node"]["nominal_torque_nm"],self.r["cooled_high"]["nominal_torque_nm"])
        with self.assertRaisesRegex(ValueError,"mixed"):
            read(CSV.replace("cooled_high,forced,20,2","cooled_high,still,20,2"))

    def test_censored_not_qualified(self):
        self.assertEqual(self.r["censored"]["status"],"censored_no_duration_claim")

    def test_missing_channel_and_discontinuity(self):
        y=read(CSV.replace("35.04,46,46.06","35.04,46,"))
        self.assertEqual(y["natural_ok"]["status"],"unknown_missing_channels")
        for z in (CSV.replace("natural_ok,still,20,2,4","natural_ok,still,20,3,4"),
                  CSV.replace("35.08,46.06,46.10","35.08,46.08,46.10")):
            with self.assertRaisesRegex(ValueError,"discontinuity"):
                read(z)

    def test_early_small_sample_not_platform(self):
        y=read("\n".join(CSV.splitlines()[:2])+"\n")
        self.assertEqual(y["natural_ok"]["status"],"paper_not_plateau")
