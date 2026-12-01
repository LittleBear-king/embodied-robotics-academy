"""Fictional two-station yields; no real manufacturing data or qualification."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Unit:
    identity: str
    first_station: tuple[str, ...]
    second_station: tuple[str, ...]
    disposition: str


P = ("pass",)
R = ("fail", "pass")
F = ("fail",)
LOT = tuple(
    Unit(name, a, b, end)
    for name, a, b, end in (
        ("A", P, P, "good"), ("B", P, P, "good"),
        ("C", P, P, "good"), ("D", P, P, "good"),
        ("E", R, P, "good"), ("F", P, R, "good"),
        ("G", P, R, "good"), ("H", P, F, "scrap"),
        ("I", F, (), "scrap"), ("J", P, (), "pending"),
    )
)


def summarize(units):
    if len({u.identity for u in units}) != len(units):
        raise ValueError("duplicate synthetic identity")
    for u in units:
        histories = (u.first_station, u.second_station)
        if not u.first_station or (u.second_station and u.first_station[-1] != "pass"):
            raise ValueError("missing upstream station history")
        if any(val not in {"pass", "fail"} for h in histories for val in h):
            raise ValueError("unknown observation")
        if u.disposition not in {"good", "scrap", "pending"}:
            raise ValueError("unknown disposition")
        if u.disposition == "good" and not all(h and h[-1] == "pass" for h in histories):
            raise ValueError("good requires complete pass records")
    def bounds(definite, possible, size):
        return (Q(definite, size), Q(definite+possible, size)) if size else None
    reached = [u for u in units if u.second_station]
    closed = [u for u in units if u.disposition != "pending"]
    final_good = sum(u.disposition == "good" for u in closed)
    pending = [u for u in units if u.disposition == "pending"]
    direct = [u for u in closed if u.disposition == "good" and u.first_station == P and u.second_station == P]
    possible_direct = sum(u.first_station == P and u.second_station in ((), P) for u in pending)
    return {
        "station2_first_pass": (sum(u.second_station[0] == "pass" for u in reached), len(reached)),
        "closed_final_good": (final_good, len(closed)),
        "all_started_direct_confirmed": (len(direct), len(units)),
        "all_started_final_bounds": bounds(final_good, len(pending), len(units)),
        "all_started_direct_bounds": bounds(len(direct), possible_direct, len(units)),
        "pending": tuple(u.identity for u in pending),
    }


class Test(unittest.TestCase):
    def test_exact_three_denominators(self):
        r = summarize(LOT)
        self.assertEqual([r[k] for k in ("station2_first_pass", "closed_final_good", "all_started_direct_confirmed")],
                         [(5, 8), (7, 9), (4, 10)])

    def test_pending_bounds_not_held_as_fail_or_good(self):
        r = summarize(LOT)
        self.assertEqual(r["pending"], ("J",))
        self.assertEqual(r["all_started_final_bounds"], (Q(7, 10), Q(8, 10)))
        self.assertEqual(r["all_started_direct_bounds"], (Q(4, 10), Q(5, 10)))

    def test_successful_retest_not_direct_completion(self):
        u = LOT[4]
        self.assertEqual(summarize((u,))["closed_final_good"], (1, 1))
        self.assertEqual(summarize((u,))["all_started_direct_confirmed"], (0, 1))
        with self.assertRaises(ValueError):
            summarize((replace(LOT[-1], disposition="good"),))

    def test_duplicate_and_empty_measurement(self):
        with self.assertRaises(ValueError):
            summarize(LOT+(LOT[0],))
        self.assertIsNone(summarize(())["all_started_direct_bounds"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    else:
        for name, result in summarize(LOT).items():
            print(name, result)
