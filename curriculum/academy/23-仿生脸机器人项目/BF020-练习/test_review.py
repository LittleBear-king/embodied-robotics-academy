import unittest
from dataclasses import replace
from review import review,BASE

class Packs(unittest.TestCase):
    ver="fictional-r2"
    def modify(self,kind,**changes):
        return [replace(x,**changes) if x.kind==kind else x for x in BASE]
    def test_fixture_completeness_not_device_acceptance(self):
        self.assertEqual(review(BASE,self.ver),{"state":"ready_for_offline_peer_review","evidence":6})
    def test_version_mixing_is_rejected(self):
        self.assertEqual(review(self.modify("side_view",revision="fictional-r1"),self.ver),
                         {"state":"incomplete","missing":["side_view"]})
    def test_views_can_disagree(self):
        self.assertEqual(review(self.modify("top_view",frame="other"),self.ver),
                         {"state":"frame_conflict"})
    def test_unknown_or_blocking_is_not_pass(self):
        self.assertEqual(review(self.modify("bare_skin_pair",status="unknown"),self.ver),
                         {"state":"needs_followup","flags":["bare_skin_pair"]})
        self.assertEqual(review(self.modify("blocking_issues",status="blocking"),self.ver)["state"],"needs_followup")
    def test_duplicate_evidence_type_is_not_overwritten(self):
        self.assertEqual(review((*BASE,BASE[0]),self.ver),{"state":"invalid_record"})
