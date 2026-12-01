"""Synthetic preregistration and complete matrix audit; no actual electromagnetic simulation."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json

PLAN = {
    "baseline": ["a", "b", "c"],
    "case": ["left", "right"],
    "mesh": ["coarse", "fine"],
    "material": "fiction-fixed",
    "weights": ["1/2", "1/2"],
    "endpoint": "fine",
}
# Six paper endpoint values; coarse values are synthetic perturbations, not PDE results.
FINE = {("a", "left"): 1, ("a", "right"): 9, ("b", "left"): 4,
        ("b", "right"): 4, ("c", "left"): 6, ("c", "right"): 3}


def seal(plan):
    return sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def rows(plan):
    return set(product(plan["baseline"], plan["case"], plan["mesh"], [plan["material"]]))


def summarize(plan, expected_seal, observed):
    if seal(plan) != expected_seal:
        return "CHANGED_PLAN", None
    if rows(plan) != set(observed) or any(v is None for v in observed.values()):
        return "MATRIX_NOT_COMPLETE", None
    weights = list(map(F, plan["weights"]))
    if len(weights) != len(plan["case"]) or min(weights) < 0 or sum(weights) != 1:
        raise ValueError("invalid synthetic weights")
    return "PAPER_MATRIX_COMPLETE", {
        a: sum(w * observed[a, c, plan["endpoint"], plan["material"]]
               for w, c in zip(weights, plan["case"], strict=True))
        for a in plan["baseline"]
    }


def verify():
    key = seal(PLAN)
    assert len(key) == 64
    assert key == seal(dict(reversed(tuple(PLAN.items()))))
    observed = {row: F(FINE[row[:2]]) + (F(1, 4) if row[2] == "coarse" else 0)
                for row in rows(PLAN)}
    assert len(observed) == 3 * 2 * 2
    table = summarize(PLAN, key, observed)
    # Independent fixed hand totals and ranking after dropping the unfavorable case.
    assert table == ("PAPER_MATRIX_COMPLETE", {"a": 5, "b": 4, "c": F(9, 2)})
    assert min(FINE, key=lambda k: FINE[k]) == ("a", "left")
    assert summarize(PLAN | {"case": ["left"], "weights": ["1"]}, key, observed) == ("CHANGED_PLAN", None)
    missing = observed.copy()
    del missing["a", "right", "fine", "fiction-fixed"]
    assert summarize(PLAN, key, missing) == ("MATRIX_NOT_COMPLETE", None)
    missing["a", "right", "fine", "fiction-fixed"] = None
    assert summarize(PLAN, key, missing) == ("MATRIX_NOT_COMPLETE", None)
    assert summarize(PLAN | {"material": "new-fiction"}, key, observed) == ("CHANGED_PLAN", None)
    assert summarize(PLAN | {"weights": ["3/4", "1/4"]}, key, observed) == ("CHANGED_PLAN", None)
    assert summarize(PLAN | {"endpoint": "coarse"}, key, observed) == ("CHANGED_PLAN", None)
    coarse_missing = observed.copy()
    del coarse_missing["b", "left", "coarse", "fiction-fixed"]
    assert summarize(PLAN, key, coarse_missing) == ("MATRIX_NOT_COMPLETE", None)
    print("PASS: three registered baselines, 12 cases, frozen digest, missing and shifted scope, cherry-pick reversal")
    print("Paper matrix only, no field solve, materials qualification, design or testing.")


if __name__ == "__main__":
    verify()
