from dataclasses import replace
import unittest
from trace import assess,SAMPLE

class TraceTest(unittest.TestCase):
    def test_fictional_match(self):
        self.assertEqual(assess(SAMPLE,"paper_A","inboard_pair"),
                         {"status":"fictional_match","function":"pucker"})
    def test_combined_motion_does_not_count(self):
        self.assertEqual(assess(SAMPLE,"paper_A","outer_cam"),
                         {"status":"insufficient","missing":["isolated_motion"]})
    def test_wrong_build_does_not_replace_missing(self):
        rec=replace(SAMPLE[-1],build="paper_B",isolated=True)
        self.assertEqual(assess([*SAMPLE,rec],"paper_A","outer_cam")["status"],"insufficient")
    def test_conflicting_route_claims(self):
        rec=replace(SAMPLE[2],function="corner_rotation",source="trace-other")
        self.assertEqual(assess([*SAMPLE,rec],"paper_A","inboard_pair")["status"],"conflicted")
    def test_motion_must_be_independent(self):
        rows=[SAMPLE[0],SAMPLE[1],replace(SAMPLE[2],source=SAMPLE[0].source)]
        self.assertEqual(assess(rows,"paper_A","inboard_pair")["status"],"motion_not_independent")
    def test_no_evidence_and_malformed(self):
        self.assertEqual(assess(SAMPLE,"paper_A","missing")["status"],"no_evidence")
        self.assertEqual(assess([replace(SAMPLE[0],source="")],"paper_A","inboard_pair")["status"],"invalid_record")
