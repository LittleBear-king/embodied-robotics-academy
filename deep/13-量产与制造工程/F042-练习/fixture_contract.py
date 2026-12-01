"""Synthetic contract review only; not a shop-floor approval."""
import sys
import unittest
from collections import Counter
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Record:
    ident: str = "unit-01"
    expected_variant: str = "B"
    installed_variant: str | None = "B"
    changed: bool = True
    first_piece: bool | None = True
    datum_um: int | None = 16
    gauge_valid: bool | None = True
    trace: str | None = "synthetic-01"
    hazard: bool | None = False


def review(r):
    reasons = []
    unknown = []
    if r.hazard is True:
        reasons.append("exit:confirmed")
    elif r.hazard is None:
        unknown.append("exit:unknown")
    if r.installed_variant is None:
        unknown.append("changeover:identity_missing")
    elif r.installed_variant != r.expected_variant:
        reasons.append("changeover:wrong_variant")
    if r.changed:
        if r.first_piece is False:
            reasons.append("changeover:first_piece_failed")
        elif r.first_piece is None:
            unknown.append("changeover:first_piece_missing")
    if not r.trace:
        unknown.append("record:missing")
    if r.gauge_valid is False:
        reasons.append("datum:unqualified_gauge")
    elif r.gauge_valid is None:
        unknown.append("datum:gauge_unknown")
    elif r.datum_um is None:
        unknown.append("datum:value_missing")
    elif abs(r.datum_um) > 20:
        reasons.append("datum:outside")
    # Exercise scope: electrically inert, no action beyond virtual disposition.
    status = "hold" if reasons else "pending" if unknown else "candidate"
    return status, tuple(reasons + unknown)


def cases():
    base = Record()
    yield "nominal", base
    yield "boundary", replace(base, datum_um=-20)
    yield "outside", replace(base, datum_um=-21)
    yield "misfit", replace(base, installed_variant="A")
    yield "first_piece_missing", replace(base, first_piece=None)
    yield "missing_record", replace(base, trace=None)
    yield "exit_and_missing", replace(base, hazard=True, trace=None)
    yield "gauge_unknown", replace(base, gauge_valid=None, datum_um=100)
    yield "invalid_gauge", replace(base, gauge_valid=False)
    yield "already_stable", replace(base, changed=False, first_piece=None)


class Tests(unittest.TestCase):
    def test_inclusive_window(self):
        self.assertEqual([review(Record(datum_um=i))[0] for i in (-21,-20,20,21)],
                         ["hold","candidate","candidate","hold"])

    def test_unknown_not_valid_or_confirmed_outside(self):
        self.assertEqual(review(Record(gauge_valid=None, datum_um=100)),
                         ("pending", ("datum:gauge_unknown",)))
        self.assertEqual(review(Record(gauge_valid=False, datum_um=100)),
                         ("hold", ("datum:unqualified_gauge",)))

    def test_changeover(self):
        self.assertEqual(review(Record(first_piece=False))[0], "hold")
        self.assertEqual(review(Record(first_piece=None))[0], "pending")
        self.assertEqual(review(Record(changed=False, first_piece=None))[0], "candidate")
        self.assertEqual(review(Record(installed_variant="A"))[0], "hold")

    def test_exit_precedence_preserves_missing(self):
        self.assertEqual(review(Record(hazard=True,trace=None)),
                         ("hold", ("exit:confirmed","record:missing")))
        self.assertEqual(review(Record(hazard=None))[0], "pending")

    def test_strict_fixture(self):
        results = [review(r)[0] for _,r in cases()]
        self.assertEqual(len(results), 10)
        self.assertEqual(Counter(results), {"candidate":3,"pending":3,"hold":4})


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for label, record in cases():
            print(label, *review(record))
    else:
        raise SystemExit("usage: fixture_contract.py [--test]")
