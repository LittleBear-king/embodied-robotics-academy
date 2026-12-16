import json
from fractions import Fraction as F

REFERENCE = {"left": F(3, 5), "right": F(2, 5)}
TOLERANCE = F(1, 20)
BASE = {"case": "paper-17", "meaning": "two-score-v1", "labels": ("left", "right"),
        "values": (F(3, 5), F(2, 5)), "category": "left", "attribution": "paper-A"}
ALT = dict(BASE, labels=("right", "left"), values=(F(9, 20), F(11, 20)),
           attribution="paper-B")


def require(ok, error):
    if not ok:
        raise ValueError(error)


def audit(card):
    if (card["case"], card["meaning"]) != ("paper-17", "two-score-v1"):
        return {"gate": "not_aligned"}
    labels, values = card["labels"], card["values"]
    if (len(labels) != 2 or len(values) != 2 or set(labels) != set(REFERENCE)
            or any(type(v) is not F for v in values)):
        return {"gate": "malformed"}
    mapped = dict(zip(labels, values))
    errors = {k: abs(mapped[k] - v) for k, v in REFERENCE.items()}
    value_ok = max(errors.values()) <= TOLERANCE
    category_ok = card["category"] == "left"
    return {"gate": "accepted" if value_ok and category_ok else "semantic_failure",
            "numeric": value_ok, "category": category_ok,
            "max_error": str(max(errors.values())),
            "attributed": card["attribution"] in {"paper-A", "paper-B"}}


def main():
    tests = (
        ("reference", BASE, "accepted"),
        ("declared_reorder", ALT, "accepted"),
        ("wrong_values_order", dict(ALT, values=ALT["values"][::-1]), "semantic_failure"),
        ("wrong_category", dict(ALT, category="right"), "semantic_failure"),
        ("case_mismatch", dict(ALT, case="paper-18"), "not_aligned"),
        ("meaning_mismatch", dict(ALT, meaning="other-v1"), "not_aligned"),
        ("duplicate_label", dict(ALT, labels=("left", "left")), "malformed"),
        ("partial_vector", dict(ALT, values=(F(3, 5),)), "malformed"),
        ("opaque_path", dict(ALT, attribution=None), "accepted"),
        ("cancel_sum", dict(BASE, values=(F(4, 5), F(1, 5))), "semantic_failure"),
    )
    output = {}
    for name, case, expected in tests:
        result = audit(case)
        require(result["gate"] == expected, name)
        output[name] = result
    require(output["declared_reorder"]["max_error"] == "1/20", "inclusive edge")
    require(output["wrong_category"]["numeric"], "separate category")
    require(not output["opaque_path"]["attributed"], "no path inference")
    require(sum(tests[-1][1]["values"]) == sum(REFERENCE.values())
            and not output["cancel_sum"]["numeric"], "sum blind")
    print(json.dumps(output, sort_keys=True))


if __name__ == "__main__":
    main()
