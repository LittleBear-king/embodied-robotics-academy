"""Synthetic training only: review evidence, never release real parts."""
from dataclasses import dataclass, replace
from datetime import date
from math import isfinite
import sys
import unittest


@dataclass(frozen=True)
class Scope:
    rev: str
    feature: str
    fixture: str
    instrument: str
    method: str
    unit: str


@dataclass(frozen=True)
class Gauge:
    scope: Scope
    valid_until: date
    evidence: str
    msa_accepted: bool


@dataclass(frozen=True)
class Stability:
    scope: Scope
    snapshot: str
    chart: str
    result: str


@dataclass(frozen=True)
class Capability:
    scope: Scope
    snapshot: str
    worksheet: str
    cpk: float
    ppk: float
    model_supported: bool


@dataclass(frozen=True)
class Unknown:
    key: str
    owner: str
    blocking: bool
    closure: str = ""


@dataclass(frozen=True)
class Pack:
    scope: Scope
    as_of: date
    snapshot: str
    gauge: Gauge
    stability: Stability
    capability: Capability
    unknowns: tuple[Unknown, ...]


def review(pack):
    """Reason codes accumulate; reported readiness is scoped and not release."""
    reasons = []
    g, s, c = pack.gauge, pack.stability, pack.capability
    if not pack.snapshot or any(x.scope != pack.scope for x in (g, s, c)):
        reasons.append("cross_page_scope")
    if any(x.snapshot != pack.snapshot for x in (s, c)):
        reasons.append("cross_page_snapshot")
    if not g.evidence or not g.msa_accepted or pack.as_of > g.valid_until:
        reasons.append("gauge_ineligible")
    if not s.chart or s.result != "no_prespecified_signal":
        reasons.append("stability_not_supported")
    if (not c.worksheet or not c.model_supported
            or not all(map(isfinite, (c.cpk, c.ppk)))):
        reasons.append("capability_not_supported")
    elif min(c.cpk, c.ppk) < 1.30:  # invented classroom boundary, not industry rule
        reasons.append("below_training_screen")
    if (len({u.key for u in pack.unknowns}) != len(pack.unknowns)
            or any(not (u.key and u.owner) for u in pack.unknowns)):
        reasons.append("unknown_register_invalid")
    if any(u.blocking and not u.closure for u in pack.unknowns):
        reasons.append("open_blocker")
    return ("HOLD" if reasons else "READY_FOR_REVIEW"), tuple(reasons)


def fixture():
    scope = Scope("B", "bearing-seat-dia", "F8", "G14", "M3", "mm")
    return Pack(scope, date(2027, 1, 14), "obs-frozen-B",
                Gauge(scope, date(2027, 1, 14), "gauge-study-8", True),
                Stability(scope, "obs-frozen-B", "chart-phase2-2",
                          "no_prespecified_signal"),
                Capability(scope, "obs-frozen-B", "spreadsheet-4",
                           1.52, 1.40, True),
                (Unknown("humidity-coverage", "quality", False),))


def cases():
    good = fixture()
    return {
        "coherent": good,
        "revision-mix": replace(good, gauge=replace(
            good.gauge, scope=replace(good.scope, rev="A"))),
        "resampled-chart": replace(good, stability=replace(
            good.stability, snapshot="rows-filtered-without-record")),
        "expired": replace(good, as_of=date(2027, 1, 15)),
        "drift-high-index": replace(good, stability=replace(
            good.stability, result="shift_detected")),
        "invalid-number": replace(good, capability=replace(
            good.capability, cpk=float("nan"))),
        "open-maintenance": replace(good, unknowns=(
            Unknown("fixture-maintenance", "manufacturing", True),)),
        "below-screen": replace(good, capability=replace(
            good.capability, ppk=1.29)),
    }


class ReviewTests(unittest.TestCase):
    def test_independent_case_oracle(self):
        expectations = {
            "coherent": None,
            "revision-mix": "cross_page_scope",
            "resampled-chart": "cross_page_snapshot",
            "expired": "gauge_ineligible",
            "drift-high-index": "stability_not_supported",
            "invalid-number": "capability_not_supported",
            "open-maintenance": "open_blocker",
            "below-screen": "below_training_screen",
        }
        for name, pack in cases().items():
            with self.subTest(case=name):
                code = expectations[name]
                self.assertEqual(
                    review(pack), ("HOLD", (code,)) if code else
                    ("READY_FOR_REVIEW", ()))

    def test_literal_cutoff_and_date(self):
        p = fixture()
        self.assertEqual(review(replace(p, capability=replace(
            p.capability, cpk=1.30, ppk=1.30))), ("READY_FOR_REVIEW", ()))
        self.assertEqual(review(replace(p, capability=replace(
            p.capability, ppk=1.29999))), ("HOLD", ("below_training_screen",)))

    def test_errors_accumulate_without_mutating_parent(self):
        p = fixture()
        altered = replace(p, as_of=date(2027, 2, 1), stability=replace(
            p.stability, result="unknown"), unknowns=(
                Unknown("hold", "", True),))
        self.assertEqual(review(altered), ("HOLD", (
            "gauge_ineligible", "stability_not_supported",
            "unknown_register_invalid", "open_blocker")))
        self.assertEqual(review(p), ("READY_FOR_REVIEW", ()))

    def test_all_join_fields(self):
        p = fixture()
        for name in ("feature", "fixture", "instrument", "method", "unit"):
            with self.subTest(field=name):
                modified = replace(p.scope, **{name: "different"})
                self.assertEqual(review(replace(p, capability=replace(
                    p.capability, scope=modified))), (
                        "HOLD", ("cross_page_scope",)))

    def test_retained_closure_and_duplicate_key(self):
        p = fixture()
        closed = Unknown("fixture", "owner", True, "qualification-review-17")
        self.assertEqual(review(replace(p, unknowns=(closed,))),
                         ("READY_FOR_REVIEW", ()))
        self.assertEqual(review(replace(p, unknowns=(closed, closed))),
                         ("HOLD", ("unknown_register_invalid",)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        for key, value in cases().items():
            print(key, *review(value))
    else:
        unittest.main()
