"""Fictional immutable matched role tuples; no code, firmware, connectors or actual devices."""
from itertools import product

FIRMS = {"F1": {"paper-X"}, "F2": {"paper-Y"}}
HARNESSES = {"H1": {"paper-X"}, "H2": {"paper-Y"}}
PLATFORM = {"old": "paper-X", "new": "paper-Y"}
BODY = "shared-paper-case"


def disposition(profile, body, firmware, harness):
    if None in (profile, body, firmware, harness):
        return "UNKNOWN"
    if (profile not in PLATFORM or body != BODY or firmware not in FIRMS or harness not in HARNESSES):
        return "NO_DECLARED_SCOPE"
    compatible = FIRMS[firmware] & HARNESSES[harness] & {PLATFORM[profile]}
    return "PAPER_COMPATIBLE" if compatible else "PAPER_MISMATCH"


def verify():
    truth = {("old", "F1", "H1"), ("new", "F2", "H2")}
    matrix = {(p, f, h): disposition(p, BODY, f, h)
              for p, f, h in product(("old", "new"), ("F1", "F2"), ("H1", "H2"))}
    assert {key for key, status in matrix.items() if status == "PAPER_COMPATIBLE"} == truth
    assert len(matrix) == 8 and list(matrix.values()).count("PAPER_MISMATCH") == 6
    # Same shared case, but the two deliberately crossed old/new firmware/harness pairs must fail.
    assert disposition("old", BODY, "F1", "H2") == "PAPER_MISMATCH"
    assert disposition("new", BODY, "F2", "H1") == "PAPER_MISMATCH"
    assert disposition("new", BODY, "F1", "H1") == "PAPER_MISMATCH"
    assert disposition(None, BODY, "F1", "H1") == "UNKNOWN"
    assert disposition("old", BODY, "F1", None) == "UNKNOWN"
    assert disposition("old", BODY, "F1", "H3") == "NO_DECLARED_SCOPE"
    print("PASS: hand-enumerated 2/8 tuples, both crossed combinations rejected, wrong profile, unknown/outside")
    print("Synthetic relations only, no firmware material, terminal mapping, actual compatibility or permission.")


if __name__ == "__main__":
    verify()
