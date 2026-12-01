import unittest
from decimal import Decimal as D
from fixtures import CSV
from paired_scan import analyze


class PairedScanTest(unittest.TestCase):
    def setUp(self):
        self.r=analyze(CSV)

    def test_hand_slopes_and_branch_offsets(self):
        a=self.r['trials']['A']
        self.assertEqual(a['pos']['stiffness'],D(20))
        self.assertEqual(a['neg']['stiffness'],D(25))
        self.assertEqual(a['paper_branch_separation_rad'],D('.020'))
        self.assertEqual(a['pos']['zero_load_extrapolated'],D('.010'))
        self.assertEqual(a['neg']['zero_load_extrapolated'],D('-.010'))

    def test_reference_drift_common_correction(self):
        for a in self.r['trials'].values():
            self.assertEqual(a['pos']['zero_load_extrapolated'],D('.01'))
            self.assertEqual(a['paper_branch_separation_rad'],D('.02'))
        self.assertFalse(self.r['hardware_characterized'])

    def test_conditional_intervals(self):
        a=self.r['trials']['A']['pos']['stiffness_interval']
        self.assertEqual(a,(1/D('.0525'),1/D('.0475')))
        self.assertLess(a[0],D(20))
        self.assertGreater(a[1],D(20))

    def test_repeatability_separate_from_bias(self):
        r=self.r['repeatability_summaries']
        self.assertEqual(r["pos"]["observed_span_nm"],D(".006"))
        self.assertEqual(r["pos"]["mean_error_nm"],D(".002"))
        self.assertEqual(r["neg"]["observed_span_nm"],D(".005"))
        self.assertNotEqual(r["neg"]["mean_error_nm"],0)

    def test_unresolved_and_mixed_zero(self):
        for x in (CSV.replace('.6,.060','.6,.0405'),CSV.replace('A,.020,neg','A,.024,neg')):
            with self.assertRaises(ValueError):
                analyze(x)

    def test_remove_branch_or_reverse_target(self):
        x = "\n".join(row for row in CSV.splitlines() if not row.startswith('A,.020,neg'))+"\n"
        with self.assertRaises(ValueError):
            analyze(x)
        with self.assertRaises(ValueError):
            analyze(CSV.replace('-.4,-.397','.4,-.397'))
