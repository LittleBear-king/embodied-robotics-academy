"""Classifying fictional evidence objectives, not executing any test."""
from dataclasses import dataclass, replace
from collections import Counter
import sys
import unittest


@dataclass(frozen=True)
class Request:
    name: str
    stage: str
    subject: str
    population: str


def classify(r):
    if (r.stage,r.subject,r.population)==("production","current_unit","each"):
        return "line"
    if (r.stage,r.subject,r.population)==("production","defined_lot","sample"):
        return "sample"
    if (r.stage,r.subject,r.population)==("engineering","design_claim","envelope"):
        return "design"
    return "needs_contract"


DATA = (
    Request("identity", "production","current_unit","each"),
    Request("current_reference", "production","current_unit","each"),
    Request("visual_presence", "production","current_unit","each"),
    Request("route_card", "production","current_unit","each"),
    Request("label_record", "production","current_unit","each"),
    Request("boot_report", "production","current_unit","each"),
    Request("readable_record", "production","current_unit","each"),
    Request("axis_direction", "production","current_unit","each"),
    Request("batch_surface_review", "production","defined_lot","sample"),
    Request("batch_retention_review", "production","defined_lot","sample"),
    Request("joint_distribution", "production","defined_lot","sample"),
    Request("repeat_mounting_sample", "production","defined_lot","sample"),
    Request("label_audit_sample", "production","defined_lot","sample"),
    Request("batch_record_review", "production","defined_lot","sample"),
    Request("transport_envelope", "engineering","design_claim","envelope"),
    Request("long_term_retention", "engineering","design_claim","envelope"),
    Request("thermal_range", "engineering","design_claim","envelope"),
    Request("acoustic_range", "engineering","design_claim","envelope"),
    Request("interoperability", "engineering","design_claim","envelope"),
    Request("motion_envelope", "engineering","design_claim","envelope"),
)

GOLD = dict(zip(
    ("identity","current_reference","visual_presence","route_card","label_record","boot_report",
     "readable_record","axis_direction","batch_surface_review","batch_retention_review",
     "joint_distribution","repeat_mounting_sample","label_audit_sample","batch_record_review",
     "transport_envelope","long_term_retention","thermal_range","acoustic_range",
     "interoperability","motion_envelope"),
    ["line"]*8+["sample"]*6+["design"]*6, strict=True))


class Tests(unittest.TestCase):
    def test_all_twenty_and_denominator(self):
        actual={r.name:classify(r) for r in DATA}
        self.assertEqual(actual,GOLD)
        self.assertEqual(len(actual),20)
        self.assertEqual(Counter(actual.values()),{"line":8,"sample":6,"design":6})

    def test_name_does_not_define_scope(self):
        self.assertEqual(classify(Request("retention","production","current_unit","each")),"line")
        self.assertEqual(classify(Request("retention","production","defined_lot","sample")),"sample")
        self.assertEqual(classify(Request("retention","engineering","design_claim","envelope")),"design")

    def test_incoherent_or_missing_not_guessed(self):
        self.assertEqual(classify(Request("unknown","production","defined_lot","each")),
                         "needs_contract")
        self.assertEqual(classify(replace(DATA[0],population="")),"needs_contract")
        self.assertEqual(classify(replace(DATA[-1],stage="production")),"needs_contract")

    def test_exposure_cannot_prove_use_envelope(self):
        r=Request("current test snapshot","production","current_unit","each")
        self.assertEqual(classify(r),"line")
        self.assertEqual(classify(replace(r,subject="design_claim")),"needs_contract")


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for r in DATA:
            print(r.name,classify(r))
    else:
        raise SystemExit("usage: coverage_class.py [--test]")
