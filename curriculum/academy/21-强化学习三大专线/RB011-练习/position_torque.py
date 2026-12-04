from dataclasses import dataclass, replace
from fractions import Fraction
import sys
import unittest

VERSION = "paper-v1"
LIMIT = 6

@dataclass(frozen=True)
class Command:
    mode: str = "POS"
    unit: str = "mrad"
    value: int = 4
    revision: str = VERSION
    axis: str = "hinge-A"
    epoch: int = 1
    seq: int = 7

@dataclass(frozen=True)
class Evidence:
    kind: str
    unit: str
    value: int
    source: str
    axis: str = "hinge-A"
    revision: str = VERSION
    epoch: int = 1
    seq: int = 7

UNITS = {"POS": "mrad", "TRQ": "mNm"}
SOURCE = {"POS": "paper-angle", "TRQ": "paper-load"}

def run(cmd, q, v, rows=(), supported=("POS", "TRQ")):
    result = dict(reason="OK", raw=None, adopted=None, matches=0,
                  observed=None, residual=None, physical="UNVERIFIED")
    why = None
    if cmd.revision != VERSION:
        why = "VERSION"
    elif cmd.axis != "hinge-A" or type(cmd.epoch) is not int or cmd.epoch != 1:
        why = "NAMESPACE"
    elif cmd.mode not in UNITS or cmd.mode not in supported:
        why = "MODE"
    elif cmd.unit != UNITS[cmd.mode]:
        why = "UNIT"
    elif any(type(x) is not int for x in (cmd.value, q, v, cmd.seq)) or cmd.seq < 0:
        why = "VALUE"
    if why:
        result["reason"] = why
        return result
    raw = 2 * (cmd.value - q) - v if cmd.mode == "POS" else cmd.value
    result.update(raw=raw, adopted=max(-LIMIT, min(LIMIT, raw)))
    matches = [
        obs.value for obs in rows
        if obs.kind == cmd.mode and obs.unit == UNITS[cmd.mode]
        and obs.source == SOURCE[cmd.mode] and obs.axis == cmd.axis
        and obs.revision == cmd.revision and type(obs.epoch) is int
        and obs.epoch == cmd.epoch and type(obs.seq) is int
        and obs.seq == cmd.seq and type(obs.value) is int
    ]
    result["matches"] = len(matches)
    if not matches:
        result["reason"] = "NO_OBSERVATION"
    elif len(matches) != 1:
        result["reason"] = "NONUNIQUE_OBSERVATION"
    else:
        target = cmd.value if cmd.mode == "POS" else result["adopted"]
        result.update(observed=matches[0], residual=target - matches[0])
    return result

P = Command()
T = Command(mode="TRQ", unit="mNm")
A = Evidence("POS", "mrad", 3, "paper-angle")
B = Evidence("TRQ", "mNm", 5, "paper-load")

class Checks(unittest.TestCase):
    def test_modes(self):
        self.assertEqual([run(x, 1, 0)["raw"] for x in (P, T)], [6, 4])
        self.assertEqual([run(x, 3, 2)["raw"] for x in (P, T)], [0, 4])
        self.assertEqual([run(x, 7, 1)["adopted"] for x in (P, T)], [-6, 4])

    def test_gates(self):
        for c, why in ((replace(T, unit="mrad"), "UNIT"),
                       (replace(P, revision="paper-v2"), "VERSION"),
                       (replace(P, axis="hinge-B"), "NAMESPACE"),
                       (replace(P, epoch=True), "NAMESPACE"),
                       (replace(P, value=True), "VALUE"),
                       (replace(P, mode="AUTO"), "MODE")):
            got = run(c, 1, 0, (A, B))
            self.assertEqual((got["reason"], got["adopted"]), (why, None))
        self.assertEqual(run(T, 1, 0, supported=("POS",))["reason"], "MODE")

    def test_signal_scope(self):
        self.assertEqual(run(P, 1, 0, (A, B))["residual"], 1)
        self.assertEqual(run(T, 1, 0, (A, B))["residual"], -1)
        for wrong in (B, replace(A, source="echo"), replace(A, seq=8),
                      replace(A, epoch=0), replace(A, unit="rad"),
                      replace(A, revision="paper-v0"), replace(A, axis="hinge-B"),
                      replace(A, value=False)):
            self.assertEqual(run(P, 1, 0, (wrong,))["reason"], "NO_OBSERVATION")
        self.assertEqual(run(P, 1, 0, (replace(A, value=0),))["observed"], 0)

    def test_order_and_duplicate(self):
        for rows in ((A, A), (A, replace(A, value=7)), (replace(A, value=7), A)):
            got = run(P, 1, 0, rows)
            self.assertEqual((got["reason"], got["observed"], got["matches"]),
                             ("NONUNIQUE_OBSERVATION", None, 2))

    def test_saturation_and_residual(self):
        got = run(replace(T, value=9), 1, 0, (B,))
        self.assertEqual([got[k] for k in ("raw", "adopted", "residual", "physical")],
                         [9, 6, 1, "UNVERIFIED"])
        self.assertEqual(Fraction(4, 1000), Fraction(1, 250))

    def test_fixed_grid(self):
        for p in range(-9, 10):
            for q in range(-4, 5):
                for v in range(-3, 4):
                    for c, raw in ((replace(P, value=p), sum([p, p, -q, -q, -v])),
                                   (replace(T, value=p), p)):
                        got = run(c, q, v)
                        span = sorted((raw, 6, -6))
                        self.assertEqual((got["raw"], got["adopted"]), (raw, span[1]))

def report():
    print("revision=paper-v1; axis=hinge-A; provenance=synthetic; hardware=UNVERIFIED")
    for name, c, q, v, rows in (
        ("same-number-pos", P, 1, 0, (A, B)),
        ("same-number-trq", T, 1, 0, (A, B)),
        ("over-target-pos", P, 7, 1, (A,)),
        ("torque-limit", replace(T, value=9), 1, 0, (B,)),
        ("wrong-unit", replace(T, unit="mrad"), 1, 0, (B,)),
        ("echo-is-not-angle", P, 1, 0, (replace(A, source="echo"),)),
        ("conflicting-angle", P, 1, 0, (A, replace(A, value=7))),
    ):
        r = run(c, q, v, rows)
        print(name, c.mode, c.unit, c.value, q, v, r["raw"], r["adopted"],
              r["observed"], r["residual"], r["matches"], r["reason"], r["physical"])
    print("grid=2394; raw/adopted=mNm; observation/residual=selected-mode-unit")

if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        report()
    else:
        unittest.main()
