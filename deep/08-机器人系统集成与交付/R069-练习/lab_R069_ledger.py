"""Inert stage-evidence ledger. It never runs tests on a device or grants release."""
from dataclasses import dataclass, replace
import unittest

REQUIRED = {
    "SIL": ("numeric-contract",),
    "HIL": ("interface-correspondence",),
    "FIELD": ("scope-review",),
}


@dataclass(frozen=True)
class Evidence:
    stage: str
    case: str
    revision: str
    result: str
    scope: str = "paper"


def summarize(rows, revision):
    out = {stage: dict.fromkeys(cases, "untested") for stage, cases in REQUIRED.items()}
    seen = set()
    for row in rows:
        if row.stage not in REQUIRED or row.case not in REQUIRED[row.stage]:
            raise ValueError("unknown stage/case")
        if row.result not in ("passed", "failed"):
            raise ValueError("explicit witnessed result required")
        if row.revision != revision or row.scope != "paper":
            continue
        key = (row.stage, row.case)
        if key in seen:
            raise ValueError("duplicate current evidence")
        seen.add(key)
        out[row.stage][row.case] = row.result
    return out


class Tests(unittest.TestCase):
    sil = Evidence("SIL", "numeric-contract", "B", "passed")
    hil = Evidence("HIL", "interface-correspondence", "B", "failed")
    field = Evidence("FIELD", "scope-review", "B", "passed")

    def test_sil_does_not_fill_hil_or_field(self):
        self.assertEqual(summarize([self.sil], "B"),
                         {"SIL": {"numeric-contract": "passed"},
                          "HIL": {"interface-correspondence": "untested"},
                          "FIELD": {"scope-review": "untested"}})

    def test_failed_is_not_untested(self):
        self.assertEqual(summarize([self.sil, self.hil], "B")["HIL"],
                         {"interface-correspondence": "failed"})
        self.assertEqual(summarize([self.sil], "B")["HIL"],
                         {"interface-correspondence": "untested"})

    def test_scope_and_revision_do_not_inherit(self):
        rows = [replace(self.sil, revision="A"), replace(self.hil, scope="different")]
        self.assertEqual(summarize(rows, "B"), summarize([], "B"))

    def test_no_release_key(self):
        out = summarize([self.sil, replace(self.hil, result="passed"), self.field], "B")
        self.assertEqual(set(out), set(REQUIRED))
        self.assertTrue(all(v == "passed" for stage in out.values() for v in stage.values()))

    def test_bad_or_duplicate(self):
        with self.assertRaises(ValueError):
            summarize([replace(self.sil, stage="FIELD")], "B")
        with self.assertRaises(ValueError):
            summarize([self.sil, replace(self.sil, result="failed")], "B")


if __name__ == "__main__":
    unittest.main(verbosity=2)
