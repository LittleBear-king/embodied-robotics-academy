import unittest
from fractions import Fraction as F
from classify import GOOD,report

class Jaw(unittest.TestCase):
    def fixture(self,a,b):
        return [(tag,l,r,a*l+b*r) for tag,l,r,_ in GOOD]
    def test_positive_common_opens(self):
        self.assertEqual(report(GOOD),{
            "state":"identified_in_fixture","dominant":"common",
            "positive":"opens_for_positive","slopes":{"c":"6","d":"1","l":"7/2","r":"5/2"}})
    def test_inverted_second_channel_changes_dominance(self):
        r=report(self.fixture(F(7,2),F(-5,2)))
        self.assertEqual((r["dominant"],r["positive"]),("differential","opens_for_positive"))
    def test_negative_common_closes(self):
        self.assertEqual(report(self.fixture(-3,-2))["positive"],"closes_for_positive")
    def test_tie_is_unresolved(self):
        self.assertEqual(report(self.fixture(1,F(1,8))),{"state":"unresolved"})
    def test_difference_cannot_be_explained(self):
        broken=list(GOOD); broken[0]=(*broken[0][:3],20)
        self.assertEqual(report(broken),{"state":"not_locally_additive"})
    def test_incomplete_and_duplicate(self):
        self.assertEqual(report(GOOD[:-1]),{"state":"incomplete_design"})
        self.assertEqual(report(GOOD+GOOD[:1]),{"state":"invalid_design"})
    def test_labels_do_not_override_actual_inputs(self):
        wrong=[("c+",1,-1,6),*GOOD[1:]]
        self.assertEqual(report(wrong),{"state":"invalid_design"})
