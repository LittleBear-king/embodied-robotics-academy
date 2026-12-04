"""Exact offline n-step targets for short artificial segments."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Result:
    tag: str
    used: int
    value: F | None = None
    tail: F | None = None


def nstep(rewards, final, values_after, n, gamma):
    if n < 1 or len(rewards) != len(values_after) or final not in ("terminal", "cut"):
        raise ValueError("invalid contract")
    if not rewards:
        raise ValueError("empty segment")
    used = min(n, len(rewards))
    if final == "terminal" and used == len(rewards):
        tag, tail = "terminal", F(0)
    elif len(rewards) < n:
        return Result("insufficient_horizon", used)
    else:
        tail = values_after[used - 1]
        if tail is None:
            return Result("missing_endpoint", used)
        tag = "bootstrapped"
    observed = sum((gamma ** i * r for i, r in enumerate(rewards[:used])), F(0))
    return Result(tag, used, observed + gamma ** used * tail, gamma ** used * tail)


def oracle(rewards, final, values_after, n, gamma):
    selected = tuple(zip(rewards, values_after))[:n]
    k = len(selected)
    if final == "terminal" and k == len(rewards):
        tag, acc = "terminal", F(0)
    elif k != n:
        return Result("insufficient_horizon", k)
    elif selected[-1][1] is None:
        return Result("missing_endpoint", k)
    else:
        tag, acc = "bootstrapped", selected[-1][1]
    without_tail = F(0)
    for r, _ in reversed(selected):
        acc = r + gamma * acc
        without_tail = r + gamma * without_tail
    return Result(tag, k, acc, acc-without_tail)


def exhaustive():
    count = 0
    for k in range(1, 5):
        for r, v, end, n, g in product(product((-1, 0, 2), repeat=k),
                                       product((F(0), F(5), None), repeat=k),
                                       ("terminal", "cut"), range(1, 6),
                                       (F(0), F(1, 2), F(1))):
            if nstep(r, end, v, n, g) != oracle(r, end, v, n, g):
                raise ValueError((r, v, end, n, g))
            count += 1
    return count


def report():
    g = F(1, 2)
    r, v = (2, -2, 8), (F(6), F(10), None)
    return {"complete": [vars(nstep(r, "terminal", v, n, g)) for n in (1, 2, 3, 4)],
            "cut_two": vars(nstep(r[:2], "cut", v[:2], 2, g)),
            "cut_three": vars(nstep(r[:2], "cut", v[:2], 3, g)),
            "missing_two": vars(nstep(r[:2], "cut", (v[0], None), 2, g)),
            "wrong_tail_exponent_n2": str(1 + g * v[1]),
            "longer_tail_error_counterexample": ["0", "2"],
            "oracle_comparisons": exhaustive()}


class Tests(unittest.TestCase):
    def test_complete(self):
        self.assertEqual([r["value"] for r in report()["complete"]],
                         [F(5), F(7, 2), F(3), F(3)])

    def test_terminal_mask(self):
        self.assertEqual(nstep((2,), "terminal", (F(99),), 3, F(1, 2)),
                         Result("terminal", 1, F(2), F(0)))

    def test_cuts(self):
        r = report()
        self.assertEqual(r["cut_two"]["value"], F(7, 2))
        self.assertEqual(r["cut_three"]["tag"], "insufficient_horizon")
        self.assertEqual(r["missing_two"]["tag"], "missing_endpoint")

    def test_wrong_exponent(self):
        self.assertEqual(report()["wrong_tail_exponent_n2"], "6")
        g = F(1, 2)
        first = nstep((0, 0, 0), "terminal", (F(0), F(8), None), 1, g)
        second = nstep((0, 0, 0), "terminal", (F(0), F(8), None), 2, g)
        self.assertEqual((first.value, second.value), (0, 2))

    def test_independent(self):
        self.assertEqual(exhaustive(), 221400)

    def test_bad_contract(self):
        with self.assertRaises(ValueError):
            nstep((1,), "other", (None,), 2, F(1, 2))
        with self.assertRaises(ValueError):
            nstep((1,), "cut", (), 2, F(1, 2))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
