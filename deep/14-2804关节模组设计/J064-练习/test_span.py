from fractions import Fraction as F
from unittest import TestCase
from span import geometry, pair_spread


class SpanTests(TestCase):
    def test_independent_pairwise_and_grid_reference(self):
        for a in range(-3, 4):
            for b in range(-3,4):
                phase = (F(a), F(b), F(-a-b))
                result = geometry(phase, F(4))
                manual = [F(k,2) for k in range(-20,21)
                          if all(-2 <= p+F(k,2) <= 2 for p in phase)]
                self.assertEqual(result["headroom"], 4 - pair_spread(phase))
                self.assertEqual(result["offset_interval"],
                                 (min(manual), max(manual)) if manual else None)

    def test_inside_touch_and_outside(self):
        r = [geometry(tuple(map(F,r)), F(4)) for r in ((2,-1,-1),(2,0,-2),(3,-1,-2))]
        self.assertEqual([x["headroom"] for x in r], [1,0,-1])
        self.assertEqual(r[1]["offset_interval"], (0,0))
        self.assertIsNone(r[2]["offset_interval"])
        self.assertEqual(r[2]["radial_fraction"], F(4,5))

    def test_radial_diagnostic_is_not_timing_and_does_not_preserve_differences(self):
        phase = (F(3), F(-1), F(-2))
        alpha = geometry(phase, F(4))["radial_fraction"]
        after = tuple(v*alpha for v in phase)
        self.assertEqual(pair_spread(after), 4)
        self.assertEqual(after[0]-after[-1], alpha*(phase[0]-phase[-1]))

    def test_common_offset_preserves_every_phase_difference(self):
        v = (F(2),F(-1),F(-1))
        shift = geometry(v,F(4))["paper_balanced_center"]
        for i,j in ((0,1),(0,2),(1,2)):
            self.assertEqual(v[i]+shift-(v[j]+shift), v[i]-v[j])

    def test_rail_shrink_removes_geometric_eligibility(self):
        v = (F(2), F(-1), F(-1))
        self.assertIsNotNone(geometry(v, F(4))["offset_interval"])
        self.assertIsNone(geometry(v, F(2))["offset_interval"])

    def test_bad_scope_evidence_refused(self):
        for v, rail in [((F(1), F(1), F(1)),F(4)), ((F(0),)*3,F(0))]:
            with self.assertRaises(ValueError):
                geometry(v, rail)
