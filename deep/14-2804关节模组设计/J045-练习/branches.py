"""Synthetic circular inference only; no device interface."""
from fractions import Fraction as F


def circular_distance(a, b):
    d = (a - b) % 1
    return min(d, 1 - d)


def assess(phase, phase_halfwidth, witness_center, witness_halfwidth,
           *, phase_session, witness_session):
    if phase_session != witness_session or not phase_session:
        return "evidence_invalid", ()
    values = (phase, phase_halfwidth, witness_center, witness_halfwidth)
    if any(not isinstance(x, F) for x in values):
        return "evidence_invalid", ()
    if not (0 <= phase < 1 and 0 <= witness_center < 1 and
            0 <= phase_halfwidth < F(1, 2) and
            0 <= witness_halfwidth <= F(1, 2)):
        return "evidence_invalid", ()
    centers = tuple((phase + k) / 4 for k in range(4))
    allowance = witness_halfwidth + phase_halfwidth / 4
    possible = tuple(c for c in centers
                     if circular_distance(c, witness_center) <= allowance)
    state = {0: "inconsistent", 1: "one_branch"}.get(len(possible), "ambiguous")
    return state, possible


def main():
    witnesses = [
        ("unique", F(5, 16), F(1, 32)),
        ("ambiguous", F(3, 16), F(1, 8)),
        ("none", F(3, 16), F(1, 32)),
        ("crosses zero", F(63, 64), F(5, 64)),
        ("uninformative", F(0), F(1, 2)),
    ]
    print("SYNTHETIC ONLY. No motion or initialization.")
    for case, center, width in witnesses:
        state, retained = assess(F(1, 4), F(0), center, width,
                                 phase_session="paper", witness_session="paper")
        print(case, state, [str(x) for x in retained])


if __name__ == "__main__":
    main()
