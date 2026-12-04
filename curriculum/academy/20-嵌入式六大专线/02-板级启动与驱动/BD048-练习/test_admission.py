from itertools import product
from unittest import TestCase

from admission import Evidence, Case, decide


class TableTest(TestCase):
    def test_boolean_requirement_table(self):
        table = {("A", "r1", "plain"): frozenset({"sample"})}
        for trusted, intended, match, qualified, demand in product((False, True), repeat=5):
            observed = ("A", "r1" if match else "other", "plain")
            wanted = observed if intended else ("B", observed[1], "plain")
            fields = Evidence(observed, "dock", trusted)
            actual = decide(Case(wanted, "dock", fields, "sample" if demand else "coherent",
                                 qualified), table)
            oracle = ["unknown"] * 32
            for i in range(16, 24):
                oracle[i] = "mismatch"
            for i in range(24, 28):
                oracle[i] = "unlisted"
            oracle[28:32] = ["operation-unlisted", "unknown",
                              "operation-unlisted", "qualified"]
            idx = 16*trusted + 8*intended + 4*match + 2*qualified + demand
            self.assertEqual(actual, oracle[idx])

    def test_same_family_but_revision_and_mode_matter(self):
        table = {("A", "r1", "plain"): {"sample"},
                 ("A", "r2", "plain"): {"sample", "coherent"},
                 ("A", "r2", "buffer"): {"sample"}}
        for key, expected in [(("A", "r1", "plain"), "operation-unlisted"),
                              (("A", "r2", "plain"), "qualified"),
                              (("A", "r2", "buffer"), "operation-unlisted"),
                              (("A", "r9", "plain"), "unlisted")]:
            event = Evidence(key, "dock", True)
            self.assertEqual(decide(Case(key, "dock", event, "coherent", True), table),
                             expected)

    def test_scope_and_missing_are_not_identifier_zero(self):
        key = ("A", "r1", "plain")
        good = {key: {"sample"}}
        for event in [None, Evidence(key, "other-dock", True),
                      Evidence(("A", "", "plain"), "dock", True),
                      Evidence(key, "dock", None)]:
            self.assertEqual(decide(Case(key, "dock", event, "sample", True), good),
                             "unknown")

    def test_paper_qualification_is_not_an_external_action(self):
        key = ("A", "r1", "plain")
        source = Evidence(key, "dock", True)
        self.assertEqual(decide(Case(key, "dock", source, "sample", None), {key: {"sample"}}),
                         "unknown")
