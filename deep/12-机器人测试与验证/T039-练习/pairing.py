"""Synthetic paired evidence; no controller, hardware, clocks or network."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Key:
    scene: str = "paper-stimulus"
    revision: str = "contract-1"
    tick: int = 4
    epoch: str = "paper-A"
    unit: str = "virtual-mm"


@dataclass(frozen=True)
class Pair:
    expected_key: Key
    observed_key: Key
    ideal: Q
    observed: Q | None
    independently_linked: bool = True
    fixture_seen: bool = True
    quantum: Q | None = None
    shadow_before_round: Q | None = None


BASE = Pair(Key(), Key(), Q(7, 5), Q(7, 5))


def nearest_away(z, quantum):
    if quantum <= 0:
        raise ValueError("positive quantum required")
    units, remainder = divmod(abs(z), quantum)
    return (-1 if z < 0 else 1)*quantum*(units + (2*remainder >= quantum))


def audit(p):
    if p.expected_key != p.observed_key:
        return "not-paired", None
    if not p.independently_linked or not p.fixture_seen or p.observed is None:
        return "fixture-evidence-missing", None
    if p.quantum is not None and p.quantum <= 0:
        raise ValueError("bad published quantum")
    if p.shadow_before_round is not None:
        shadow = p.shadow_before_round
        predicted = nearest_away(shadow, p.quantum) if p.quantum is not None else shadow
        if predicted != p.observed:
            return "unknown", p.observed-predicted
        model_delta = shadow-p.ideal
        round_delta = predicted-shadow
        if model_delta and round_delta:
            return "mixed-consistent", (model_delta, round_delta)
        if model_delta:
            return "model-consistent", (model_delta, round_delta)
        if round_delta:
            return "quantization-consistent", (model_delta, round_delta)
        return "direct-agreement", (Q(0), Q(0))
    if p.observed == p.ideal:
        return "direct-agreement", None
    return "unknown", p.observed-p.ideal


class Checks(unittest.TestCase):
    def test_identity_before_numbers(self):
        for change in (dict(tick=5), dict(unit="virtual-m"), dict(epoch="paper-B"),
                       dict(revision="contract-2"), dict(scene="different")):
            p = replace(BASE, observed_key=replace(BASE.observed_key, **change))
            self.assertEqual(audit(p), ("not-paired", None))

    def test_missing_fixture_or_shadow(self):
        p = replace(BASE, observed=Q(1), quantum=Q(1))
        self.assertEqual(audit(p)[0], "unknown")
        self.assertEqual(audit(replace(p, fixture_seen=False))[0], "fixture-evidence-missing")
        self.assertEqual(audit(replace(p, independently_linked=False))[0],
                         "fixture-evidence-missing")

    def test_only_rounding_requires_matching_shadow(self):
        p = replace(BASE, observed=Q(1), quantum=Q(1), shadow_before_round=Q(7,5))
        self.assertEqual(audit(p), ("quantization-consistent", (Q(0), Q(-2,5))))
        self.assertEqual(audit(replace(p, observed=Q(2))), ("unknown", Q(1)))

    def test_only_model_and_mixed(self):
        p = replace(BASE, observed=Q(17,10), shadow_before_round=Q(17,10))
        self.assertEqual(audit(p), ("model-consistent", (Q(3,10), Q(0))))
        p = replace(p, observed=Q(2), quantum=Q(1))
        self.assertEqual(audit(p), ("mixed-consistent", (Q(3,10), Q(3,10))))

    def test_equal_final_can_hide_two_opposite_deltas(self):
        p = replace(BASE, ideal=Q(1), observed=Q(1), quantum=Q(1),
                    shadow_before_round=Q(6,5))
        label, parts = audit(p)
        self.assertEqual(label, "mixed-consistent")
        self.assertEqual(parts, (Q(1,5), Q(-1,5)))
        self.assertEqual(sum(parts), 0)

    def test_bounds_and_ties(self):
        for z, expected in ((Q(3,2), Q(2)), (Q(-3,2), Q(-2)), (Q(149,100), Q(1))):
            got = nearest_away(z, Q(1))
            self.assertEqual(got, expected)
            self.assertLessEqual(abs(z-got), Q(1,2))
        with self.assertRaises(ValueError):
            audit(replace(BASE, quantum=Q(0)))


def demo():
    for name, p in (("clean", BASE),
                    ("missing fixture", replace(BASE, fixture_seen=False, observed=Q(999))),
                    ("no shadow", replace(BASE, observed=Q(1), quantum=Q(1))),
                    ("rounding", replace(BASE, observed=Q(1), quantum=Q(1),
                                         shadow_before_round=Q(7,5))),
                    ("both", replace(BASE, observed=Q(2), quantum=Q(1),
                                      shadow_before_round=Q(17,10)))):
        print(name, audit(p))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("pass no arguments or --test")
