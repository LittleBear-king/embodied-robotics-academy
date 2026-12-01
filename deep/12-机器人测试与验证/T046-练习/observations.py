"""Synthetic integer-valued observations. No dependencies or hardware."""
from dataclasses import dataclass, replace
import sys
import unittest

LOW, HIGH = -10, 10


@dataclass(frozen=True)
class Row:
    tick: int
    ref: int | None
    value: int
    fresh: bool = True


def fixture(refs, variant="clean", start=0, stop=None):
    refs = tuple(refs)
    if stop is None:
        stop = len(refs)
    if variant not in ("clean", "freeze", "drift", "clip"):
        raise ValueError("unknown fixture")
    if not 0 <= start < stop <= len(refs) or any(type(r) is not int for r in refs):
        raise ValueError("invalid teaching fixture")
    data = []
    for tick, r in enumerate(refs):
        value = r
        if start <= tick < stop:
            if variant == "freeze":
                value = refs[start]
            if variant == "drift":
                value = r + tick - start
            if variant == "clip":
                value = max(LOW, min(HIGH, r))
        data.append(Row(tick, r, value))
    return tuple(data)


def diagnose(samples):
    if len(samples) < 4 or any(
        type(row.tick) is not int or type(row.value) is not int
        or (row.ref is not None and type(row.ref) is not int)
        or type(row.fresh) is not bool
        for row in samples
    ):
        raise ValueError("invalid trace")
    if any(b.tick != a.tick + 1 for a, b in zip(samples, samples[1:])):
        raise ValueError("need consecutive virtual ticks")
    if any(not row.fresh for row in samples):
        return "freshness evidence missing"
    if any(row.ref is None for row in samples):
        return "insufficient independent reference"
    values = [row.value for row in samples]
    refs = [row.ref for row in samples]
    if (all(LOW <= v <= HIGH for v in values)
        and sum(v == LOW and r < LOW or v == HIGH and r > HIGH
                for r, v in zip(refs, values)) >= 2
        and all(v == max(LOW, min(HIGH, r)) for r, v in zip(refs, values))):
        return "clip-compatible"
    if len(set(values)) == 1 and len(set(refs)) >= 3:
        return "freeze-compatible"
    residuals = [v - r for r, v in zip(refs, values)]
    steps = [b - a for a, b in zip(residuals, residuals[1:])]
    if residuals == [0] * len(samples):
        return "consistent with reference"
    if steps[0] != 0 and len(set(steps)) == 1:
        return "linear drift-compatible"
    return "unclassified discrepancy"


CASES = {
    "true stationary": ((3, 3, 3, 3, 3, 3), "clean"),
    "flat during independent change": ((3, 4, 5, 6, 7, 8), "freeze"),
    "growing residual": ((3, 4, 3, 4, 3, 4), "drift"),
    "high rail then exit": ((3, 9, 11, 13, 14, 9), "clip"),
    "same plateau no departure": ((10, 10, 10, 10, 10, 10), "clean"),
}


class Checks(unittest.TestCase):
    def test_table(self):
        expected = ("consistent with reference", "freeze-compatible",
                    "linear drift-compatible", "clip-compatible", "consistent with reference")
        self.assertEqual(tuple(diagnose(fixture(*args)) for args in CASES.values()), expected)

    def test_identical_output_not_identical_cause(self):
        a, b = (fixture(*args) for args in list(CASES.values())[:2])
        self.assertEqual([r.value for r in a], [r.value for r in b])
        a, b = (tuple(replace(r, ref=None) for r in seq) for seq in (a, b))
        self.assertEqual(a, b)
        self.assertEqual(diagnose(a), "insufficient independent reference")

    def test_rail_not_enough_and_both_sides(self):
        a = fixture((-9, -11, -13, -8, -5), "clip")
        self.assertEqual(diagnose(a), "clip-compatible")
        b = fixture((9, 10, 10, 9))
        self.assertEqual(diagnose(b), "consistent with reference")

    def test_drift_on_residual_not_raw_ramp(self):
        a = fixture((2, 3, 4, 5), "clean")
        self.assertEqual(diagnose(a), "consistent with reference")
        self.assertEqual(diagnose(fixture((4, 4, 4, 4), "drift")), "linear drift-compatible")
        self.assertEqual(diagnose(tuple(replace(r, value=r.value+1) for r in a)),
                         "unclassified discrepancy")

    def test_scoped_window_and_original_unchanged(self):
        refs = (3, 4, 5, 6, 7, 8)
        a, b = fixture(refs), fixture(refs, "freeze", 1, 5)
        self.assertEqual([x.tick for x, y in zip(a, b) if x != y], [2, 3, 4])
        self.assertEqual(a, fixture(refs))
        self.assertEqual(diagnose(b[1:5]), "freeze-compatible")

    def test_freshness_is_separate(self):
        a = fixture((3, 3, 3, 3))
        self.assertEqual(diagnose((replace(a[0], fresh=False), *a[1:])),
                         "freshness evidence missing")

    def test_guards(self):
        a = fixture((3, 4, 5, 6, 7))
        for items in (a[:3], a[::-1], (a[0], *a[2:])):
            with self.assertRaises(ValueError):
                diagnose(items)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        for name, args in CASES.items():
            data = fixture(*args)
            print(name, [r.value for r in data], "=>", diagnose(data))
        print("all labels describe compatibility in a synthetic fixture only")
    else:
        sys.exit("use --test or no argument")
