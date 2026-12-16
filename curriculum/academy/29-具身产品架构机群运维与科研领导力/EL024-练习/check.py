"""Two hypothetical paper-exhibit worlds sharing the same bench facts."""
from fractions import Fraction as F

BENCH = {"plain": 1, "folded": 1}
WEIGHTS = {"plain": F(3, 4), "folded": F(1, 4)}
WORLDS = (
    {"bench": BENCH, "exhibit": {"plain": 1, "folded": 0}},
    {"bench": BENCH, "exhibit": {"plain": 1, "folded": 1}},
)

def aggregate(scores, weights):
    if set(scores) != set(weights) or sum(weights.values()) != 1:
        raise ValueError("scope does not align")
    return sum(weights[k] * scores[k] for k in weights)

def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

check("frozen bench facts agree", WORLDS[0]["bench"], WORLDS[1]["bench"])
check("bench tally", aggregate(BENCH, WEIGHTS), 1)
check("paper hall alternate A", aggregate(WORLDS[0]["exhibit"], WEIGHTS), F(3, 4))
check("paper hall alternate B", aggregate(WORLDS[1]["exhibit"], WEIGHTS), 1)
check("bench does not identify exhibit tally", len({aggregate(w["exhibit"], WEIGHTS) for w in WORLDS}), 2)
check("folded context flips only under model A", [w["bench"]["folded"] - w["exhibit"]["folded"] for w in WORLDS], [1, 0])
check("context proportion matters", aggregate(WORLDS[0]["exhibit"], {"plain": F(1, 2), "folded": F(1, 2)}), F(1, 2))
check("excluding folded changes question", aggregate({"plain": 1}, {"plain": F(1)}), 1)
check("plain witnessed in both candidate contexts", {w["exhibit"]["plain"] for w in WORLDS}, {1})
check("folded left open under stated context knowledge", {w["exhibit"]["folded"] for w in WORLDS}, {0, 1})
try:
    aggregate({"plain": 1}, WEIGHTS)
except ValueError:
    print("missing target stratum: rejected")
else:
    raise AssertionError("unwitnessed stratum was silently removed")
