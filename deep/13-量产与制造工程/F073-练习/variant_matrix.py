"""Two inert model IDs and three options; no actual options, product, manufacturing or releases."""
from itertools import combinations

OPTIONS = ("X", "Y", "Z")


def state(model, selected):
    if model is None or selected is None:
        return "UNKNOWN"
    if model not in ("A", "B") or len(selected) != len(set(selected)) or not set(selected) <= set(OPTIONS):
        return "BAD_ID_OR_DUPLICATE"
    x, y, z = (o in selected for o in OPTIONS)
    if model == "A":
        return "ILLEGAL_PAPER" if z or (y and not x) else "LEGAL_PAPER"
    return "ILLEGAL_PAPER" if (x and y) or (z and not y) else "LEGAL_PAPER"


def binding(model, selected):
    if state(model, selected) != "LEGAL_PAPER":
        return None
    return (f"{model}-shell", "Y-bus" if "Y" in selected else "base-bus",
            "X-mount" if "X" in selected else "base-mount",
            "Z-image" if "Z" in selected else "base-image")


def verify():
    keys = [group for k in range(len(OPTIONS)+1) for group in combinations(OPTIONS, k)]
    actual = {(m, group) for m in ("A", "B") for group in keys if state(m, group) == "LEGAL_PAPER"}
    # Independent manually enumerated branches for the two baseline families.
    expected = {("A", ()), ("A", ("X",)), ("A", ("X", "Y")),
                ("B", ()), ("B", ("X",)), ("B", ("Y",)), ("B", ("Y", "Z"))}
    assert actual == expected and len(keys)*2 == 16
    assert binding("A", ("Y", "X")) == ("A-shell", "Y-bus", "X-mount", "base-image")
    assert binding("B", ("Y", "Z")) == ("B-shell", "Y-bus", "base-mount", "Z-image")
    assert binding("A", ("Y", "Z")) is None
    assert state("B", ("X", "X")) == "BAD_ID_OR_DUPLICATE"
    assert state("B", ("unlisted",)) == "BAD_ID_OR_DUPLICATE"
    assert state("B", None) == "UNKNOWN" and state("B", ()) == "LEGAL_PAPER"
    print("PASS: independent 7 of 16 legal paper combinations, binds per variant, unknown distinct from empty")
    print("Synthetic choices only; no real compatibility, design, procurement or execution.")


if __name__ == "__main__":
    verify()
