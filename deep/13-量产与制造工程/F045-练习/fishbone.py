"""Synthetic audit fixture, not operating or diagnosing actual hardware."""
import sys
import unittest
from collections import Counter
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Row:
    ident: str
    stage: str
    defect: bool | None
    material_mismatch: bool | None = False
    path_changed: bool | None = False
    setup_shifted: bool | None = False
    meter_valid: bool | None = True
    condition_changed: bool | None = False
    checklist_missing: bool | None = False


BRANCHES = (
    ("material", "material_mismatch"),
    ("method", "path_changed"),
    ("machine", "setup_shifted"),
    ("environment", "condition_changed"),
    ("human_or_handoff", "checklist_missing"),
)


def notes(row):
    raised = []
    for family, field in BRANCHES:
        value = getattr(row, field)
        if value is not False:
            raised.append((family, "unknown" if value is None else "candidate"))
    if row.meter_valid is not True:
        raised.append(("measurement", "unknown" if row.meter_valid is None else "invalid"))
    if row.meter_valid is not True or row.defect is None:
        status = "unknown"
    else:
        status = "observed_defect" if row.defect else "observed_clear"
    return status, tuple(raised)


def records():
    yield Row("S01", "solder", True, material_mismatch=True, setup_shifted=True)
    yield Row("S02", "solder", False, setup_shifted=True)
    yield Row("C01", "coat", True, path_changed=True, condition_changed=True)
    yield Row("C02", "coat", None, path_changed=True, condition_changed=None)
    yield Row("W01", "clean", True, meter_valid=False, checklist_missing=True)
    yield Row("W02", "clean", False, meter_valid=True, checklist_missing=None)


def fractions(data):
    return Counter(notes(row)[0] for row in data)


class Tests(unittest.TestCase):
    def test_denominator_and_separation(self):
        self.assertEqual(fractions(records()),
                         {"observed_clear":2,"observed_defect":2,"unknown":2})

    def test_invalid_is_not_defect_or_clear(self):
        r = Row("X","clean",True,meter_valid=False)
        self.assertEqual(notes(r),("unknown",(("measurement","invalid"),)))
        self.assertEqual(notes(replace(r,defect=False))[0], "unknown")

    def test_missing_context_does_not_erase_result(self):
        self.assertEqual(notes(Row("X","coat",False,condition_changed=None)),
                         ("observed_clear",(("environment","unknown"),)))

    def test_two_candidates_no_cause_claim(self):
        r=next(records())
        self.assertEqual(notes(r),("observed_defect",
                                  (("material","candidate"),("machine","candidate"))))
        self.assertIn(("machine","candidate"),notes(list(records())[1])[1])

    def test_missing_is_not_zero(self):
        r = Row("X","coat",None)
        self.assertEqual(notes(r),("unknown",()))
        self.assertEqual(notes(replace(r,defect=False)),("observed_clear",()))


if __name__=="__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for r in records():
            print(r.ident,r.stage,*notes(r))
        print(dict(fractions(records())))
    else:
        raise SystemExit("usage: fishbone.py [--test]")
