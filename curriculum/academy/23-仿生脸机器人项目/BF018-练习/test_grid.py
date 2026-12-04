import unittest
from grid import summarize,TRIALS

class GridTests(unittest.TestCase):
    def test_mean_can_hide_spread(self):
        r=summarize(TRIALS)["results"]
        self.assertEqual(r["smooth"]["mean_projected_change"],r["uneven"]["mean_projected_change"])
        self.assertEqual((r["smooth"]["spread"],r["uneven"]["spread"]),("0","1/5"))
    def test_in_plane_cannot_stand_in_for_depth(self):
        r=summarize(TRIALS)["results"]
        self.assertEqual(r["smooth"]["spread"],r["depth_flag"]["spread"])
        self.assertEqual((r["smooth"]["observed_depth_span"],r["depth_flag"]["observed_depth_span"]),(0,2))
    def test_stroke_must_match(self):
        r={**TRIALS,"smooth":{**TRIALS["smooth"],"stroke":3}}
        self.assertEqual(summarize(r),{"state":"different_stroke"})
    def test_missing_is_not_zero(self):
        r={**TRIALS,"smooth":{**TRIALS["smooth"],"points":(None,)*4}}
        self.assertEqual(summarize(r),{"state":"missing_observation","specimen":"smooth"})
    def test_incomplete_experiment(self):
        self.assertEqual(summarize({}),{"state":"missing_specimen"})
