"""Read synthetic classroom cards; do not load CAD, simulation software, devices or stock systems."""
from copy import deepcopy
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import csv
import json
import sys
import unittest

HERE = Path(__file__).parent
REV = "D-K100-r1"
SCOPE = "PAPER_ONLY_NO_MANUFACTURE"


def load():
    with (HERE/"bom.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return json.loads((HERE/"paper_sim.json").read_text(encoding="utf-8")), rows


def interval(pair):
    a, s = map(Q, pair)
    if s < 0 or a < s:
        raise ValueError("bad dimension")
    return a-s, a+s


def review(sim, bom):
    if (sim["scope"], sim["revision"], sim["datum"], sim["units"]) != (
            "synthetic-paper-replay", REV, "inner-face-A",
            {"length": "mm", "mass": "g", "force": "N", "moment": "N*m"}):
        raise ValueError("wrong paper contract")
    if any(row["revision"] != REV or row["variant"] not in sim["variants"]
           or row["role"] not in {"installed", "spare"} for row in bom):
        raise ValueError("wrong BOM identity or role")

    demand = tuple(Q(x)*Q(sim["force"])/1000 for x in sim["pose_perpendicular_mm"])
    req_l, req_h = map(Q, sim["gap_limit"])
    results = {}
    for name, p in sim["variants"].items():
        w, t, sh = (interval(p[k]) for k in ("width", "core", "shim"))
        corners = [a-b-c-d for a, b, c, d in product(w, t, sh, sh)]
        gap = min(corners), max(corners)
        g = sum(Q(r["grams_each"])*int(r["count"]) for r in bom
                if r["variant"] == name and r["role"] == "installed")
        reasons = tuple(k for k, fail in (
            ("gap", not req_l <= gap[0] <= gap[1] <= req_h),
            ("mass", g != Q(p["expected_mass"])),
            ("static-moment", max(demand) > Q(p["capacity"])),
        ) if fail)
        results[name] = gap, g, demand, reasons
    return SCOPE, results


class Tests(unittest.TestCase):
    def test_two_rows_and_exact_signed_worst_case(self):
        scope, data = review(*load())
        self.assertEqual(scope, SCOPE)
        self.assertEqual(data["A"], ((Q(".50"), Q("1.10")), 45,
                                     (Q(".225"), Q(".135"), 0), ()))
        self.assertEqual(data["B"], ((0, Q(".60")), 38,
                                     (Q(".225"), Q(".135"), 0), ("gap",)))

    def test_spare_is_not_physical_mass(self):
        s, b = load()
        next(r for r in b if r["role"] == "spare")["role"] = "installed"
        self.assertEqual(review(s, b)[1]["A"][-1], ("mass",))

    def test_wrong_frame_and_revision_block_cross_tool_interpretation(self):
        s, b = load()
        for key in ("revision", "datum"):
            changed = deepcopy(s)
            changed[key] = "unbound"
            with self.assertRaises(ValueError):
                review(changed, b)

    def test_good_clearance_does_not_cover_moment(self):
        s, b = load()
        s["variants"]["A"]["capacity"] = ".20"
        self.assertEqual(review(s, b)[1]["A"][-1], ("static-moment",))

    def test_independent_b_lower_corner(self):
        self.assertEqual(Q("19.90")-Q("19.00")-Q(".45")-Q(".45"), 0)
        self.assertLess(review(*load())[1]["B"][0][0], Q(".45"))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print(review(*load()))
    else:
        unittest.main()
