"""Compare fictional cross-tool cards; no CAD, simulation, or device is invoked."""
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import json
import sys
import unittest


def load():
    return json.loads(Path(__file__).with_name("asset_cards.json").read_text(encoding="utf-8"))


def xyz_mm_to_m(raw):
    x, y, z = map(Q, raw)
    return -y/1000, x/1000, z/1000


def check(doc):
    cad, sim, bom = (doc[name] for name in ("cad", "sim", "bom"))
    reasons = []
    if len({(d["rev"], d["variant"]) for d in (cad, sim, bom)}) != 1:
        return "PAPER_ONLY", ("different-artifact",)
    if (sim["origin_from"], sim["mass_from"]) != (cad["frame_source"], cad["mass_source"]):
        reasons.append("source-binding")
    for key in ("origin", "witness"):
        if xyz_mm_to_m(cad[key+"_mm"]) != tuple(map(Q, sim[key+"_m"])):
            reasons.append(f"coordinate:{key}")
    if {k: v[0] for k, v in cad["parts"].items()} != bom["installed"]:
        reasons.append("installed-count")
    grams = sum(n*Q(g) for n, g in cad["parts"].values())
    if grams/1000 != Q(sim["mass_kg"]):
        reasons.append("mass")
    return "PAPER_ONLY", tuple(reasons)


class Tests(unittest.TestCase):
    def test_good_cards_and_manual_mass(self):
        d = load()
        self.assertEqual(check(d), ("PAPER_ONLY", ()))
        self.assertEqual(Q(d["sim"]["mass_kg"]), Q(2*10+4*3, 1000))
        self.assertEqual(xyz_mm_to_m(d["cad"]["witness_mm"]), (Q(3, 1000), Q(15, 1000), Q(8, 1000)))

    def test_matching_numeric_value_without_source_is_not_evidence(self):
        d = load()
        for key in ("origin_from", "mass_from"):
            altered = deepcopy(d)
            altered["sim"][key] = "unbound"
            self.assertEqual(check(altered)[1], ("source-binding",))

    def test_axis_swap_escapes_reference_point_only_but_witness_rejects(self):
        d = load()
        d["sim"]["witness_m"][:2] = reversed(d["sim"]["witness_m"][:2])
        self.assertEqual(check(d)[1], ("coordinate:witness",))

    def test_spares_or_different_variant_cannot_leak_into_count(self):
        d = load()
        d["bom"]["installed"]["cheek"] += d["bom"]["spares"]["cheek"]
        self.assertEqual(check(d)[1], ("installed-count",))
        d["bom"]["variant"] = "bench-B"
        self.assertEqual(check(d)[1], ("different-artifact",))

    def test_mass_unit_and_translation_reversal(self):
        d = load()
        d["sim"]["mass_kg"] = "32"
        d["sim"]["origin_m"][0] = "-0.005"
        self.assertEqual(check(d)[1], ("coordinate:origin", "mass"))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print(check(load()))
        d = load()
        d["sim"]["origin_from"] = "orphan"
        print(check(d))
    else:
        unittest.main()
