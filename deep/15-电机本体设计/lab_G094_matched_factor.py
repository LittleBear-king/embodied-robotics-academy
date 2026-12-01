"""Synthetic matched-factor contrast only. No actual material, process, test or specifications."""
from dataclasses import dataclass
from fractions import Fraction as F

@dataclass(frozen=True)
class Row:
    material: str
    block: str
    mesh: str
    observable: str
    process: str
    value: F


def read_pair(a, b):
    if a is None or b is None or (a.material, b.material) != ("paper-A", "paper-B"):
        return None
    if (a.block, a.mesh, a.observable, a.process) != (b.block, b.mesh, b.observable, b.process):
        return None
    return b.value - a.value


def valid_table(pairs):
    audit = [read_pair(a, b) for a, b in pairs]
    if any(v is None for v in audit) or [a.block for a, _ in pairs] != ["L", "R"]:
        return None
    if any((a.mesh, a.observable, a.process) != ("same-mesh", "q", "frozen-X")
           for a, _ in pairs):
        return None
    return tuple(audit), sum(audit)/2


def verify():
    left_a = Row("paper-A", "L", "same-mesh", "q", "frozen-X", F(12))
    left_b = Row("paper-B", "L", "same-mesh", "q", "frozen-X", F(9))
    right_a = Row("paper-A", "R", "same-mesh", "q", "frozen-X", F(20))
    right_b = Row("paper-B", "R", "same-mesh", "q", "frozen-X", F(19))
    scenarios = [(left_a, left_b), (right_a, right_b)]
    assert valid_table(scenarios) == ((-3, -1), -2)
    # Independent grand totals and interaction/imbalanced contrasts.
    assert F((9+19)-(12+20), 2) == -2 and ((19-20)-(9-12)) == 2
    assert right_b.value - left_a.value == 7
    assert read_pair(left_a, right_b) is None
    shifted = Row(right_b.material, right_b.block, right_b.mesh, right_b.observable, "other-process", right_b.value)
    assert read_pair(right_a, shifted) is None
    assert valid_table(scenarios[:1]) is None
    assert valid_table([(left_a, left_b), (right_a, None)]) is None
    print("PASS: matched single-factor contrasts -3/-1, fixed block mean -2, reject misleading +7 and process shift")
    print("Fictional data only; no material substitution, processing, conditions, settings, tests or qualification.")


if __name__ == "__main__":
    verify()
