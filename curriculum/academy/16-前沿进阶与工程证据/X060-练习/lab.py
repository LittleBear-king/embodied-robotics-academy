import argparse
from fractions import Fraction
from itertools import permutations, product
import json
from pathlib import Path


def overlap(x, y):
    a, b = x
    c, d = y
    both = max(0, min(b, d) - max(a, c))
    return str(Fraction(both, (b-a) + (d-c) - both))


def cycle_count(word):
    stage = count = 0
    for ch in word:
        if ch == "A":
            stage = 1
        elif ch == "B":
            if stage:
                stage = 2
        elif ch == "C":
            count += stage == 2
            stage = 0
    return count


def first_stop(word):
    active = False
    length = 0
    for i, ch in enumerate(word):
        if ch == "R":
            active, length = True, 0
        elif active:
            length += 1
            if length == 3:
                return i - 2, i
    return None


def assignment(blocked):
    cols = (0, 1)
    return [list(p) for p in permutations(cols)
            if all((i, p[i]) not in blocked for i in cols)]


def recovery(word, first, onset, deadline):
    possible, censored, status = set(), set(), set()
    for w in product(*("GF" if c == "?" else c for c in word)):
        last = next((i for i in range(1, len(w)) if w[i - 1:i + 1] == ("G", "G")), None)
        if last is None:
            age = first + len(w) - 1 - onset
            censored.add(age)
            status.add("miss" if age >= deadline else "unknown")
        else:
            age = first + last - onset
            possible.add(age)
            status.add("pass" if age <= deadline else "miss")
    return [sorted(possible), sorted(censored), sorted(status)]


def outcome(word):
    return [word[:3].count("P"), "fail" if "F" in word else "unknown" if "?" in word else "pass"]


def report():
    p, q = (0, 1, 2, 1, 0), (0, -1, -2, -1, 0)
    ar = (3, 4)
    return {
        "X051-boundary": {"touch": overlap((2, 6), (6, 8)), "equal": overlap((2, 6), (2, 6))},
        "X052-cycle": {"restart": cycle_count("ABABC"), "two": cycle_count("ABCABC")},
        "X053-stop": {"first": list(first_stop("RIIIRI")), "last_state": "RIIIRI"[-1],
                       "no_complete": first_stop("RII")},
        "X054-lag": {"base": 11 - 10, "both_shifted": (11 + 3) - (10 + 3),
                     "only_reference_shifted": 11 - (10 + 3)},
        "X055-direction": {"squared": [sum(c*c for c in v) for v in (ar, (-3, -4))],
                           "dot": [x*6 + y*8 for x, y in (ar, (-3, -4))]},
        "X056-alignment": {"same_cost": assignment(set()), "forbidden_cross": assignment({(0, 1), (1, 0)})},
        "X057-shape": {"endpoints": abs(p[0]-q[0]) + abs(p[-1]-q[-1]),
                       "aligned": sum(abs(a-b) for a, b in zip(p, q))},
        "X058-recovery": {"at_limit_or_no": recovery("FG?", 3, 1, 4),
                          "confirmed": recovery("FGG", 3, 1, 4)},
        "X059-task": {"prefix_then_fail": outcome("PPPF"), "prefix_then_pass": outcome("PPPP"),
                      "endpoint_but_missing": outcome("PP?P")},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--new-dir", type=Path, required=True)
    args = parser.parse_args()
    value = report()
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(value, sort_keys=True, indent=2)+"\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
