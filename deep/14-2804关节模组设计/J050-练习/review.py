"""Toy paper position evidence only. No activation function or device interfaces."""
from dataclasses import dataclass, replace
from fractions import Fraction as F


@dataclass(frozen=True)
class Identity:
    session: str
    event: int
    asset: str


@dataclass(frozen=True)
class Phase:
    identity: Identity
    raw_phase_turn: F
    current: bool


@dataclass(frozen=True)
class Witness:
    identity: Identity
    center_turn: F
    halfwidth_turn: F
    independent: bool


def review(expected, phase, witness, identity_matches):
    if not identity_matches or phase.identity.asset != expected.asset:
        return ("asset_unverified", ())
    if not phase.current or phase.identity != expected:
        return ("phase_unqualified", ())
    theta = phase.raw_phase_turn
    if not isinstance(theta, F) or not 0 <= theta < 1:
        return ("phase_unqualified", ())
    candidates = tuple((theta + i) / 4 for i in range(4))
    if witness is None:
        return ("no_witness", candidates)
    if (witness.identity != expected or not witness.independent
            or not isinstance(witness.center_turn, F) or not isinstance(witness.halfwidth_turn, F)
            or not 0 <= witness.center_turn < 1 or not 0 <= witness.halfwidth_turn <= F(1, 2)):
        return ("witness_unqualified", candidates)
    # Compute membership in a translated witness arc on the real line.
    possible = tuple(c for c in candidates if any(
        abs(c - witness.center_turn + shift) <= witness.halfwidth_turn
        for shift in (-1, 0, 1)))
    return ({0: "inconsistent", 1: "position_known_in_paper_model"}.get(len(possible), "ambiguous"),
            possible)


A = Identity("paper-before", 24, "fictitious calibrated version")
B = Identity("paper-after", 0, "fictitious calibrated version")
P = Phase(A, F(1, 4), True)
W = Witness(A, F(5, 16), F(1, 32), True)


if __name__ == '__main__':
    for tag, current, phase, witness, asset in [
        ("before", A, P, W, True),
        ("after no witness", B, replace(P, identity=B), None, True),
        ("after stale copied witness", B, replace(P, identity=B), W, True),
        ("after independent fresh witness", B, replace(P, identity=B),
         replace(W, identity=B, center_turn=F(13, 16)), True),
        ("after same phase wrong asset", B, replace(P, identity=B), W, False),
    ]:
        print(tag, review(current, phase, witness, asset))
