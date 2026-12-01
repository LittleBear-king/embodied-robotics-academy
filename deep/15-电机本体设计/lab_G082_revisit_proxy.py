"""Synthetic proxy with matched conditions; not a measurement or real demagnetization assessment."""
from fractions import Fraction as F

# (role, condition, candidate proxy, reference proxy). Integers are dimensionless.
BASE = ("baseline", "cool", 100, 80)
HOT = ("transient", "hot", 84, 64)
RECOVERED = ("revisit", "cool", 103, 83)
RESIDUAL = ("revisit", "cool", 95, 83)


def matched(rows):
    by_role = {row[0]: row for row in rows}
    if len(by_role) != len(rows):
        return None
    base, revisit = (by_role.get(k) for k in ("baseline", "revisit"))
    if not base or not revisit or base[1] != revisit[1]:
        return None
    if any(v is None for v in (*base[2:], *revisit[2:])):
        return None
    return (F(revisit[2]) - F(base[2])) - (F(revisit[3]) - F(base[3]))


def comparison(net, bounded_candidate_bias):
    if net is None or bounded_candidate_bias is None:
        return "UNKNOWN"
    if bounded_candidate_bias < 0:
        raise ValueError("negative synthetic bias bound")
    return ("COMPATIBLE_WITH_ZERO" if abs(net) <= bounded_candidate_bias
            else "ZERO_OUTSIDE_ASSUMED_INTERVAL")


def verify():
    d0, d1 = [matched((BASE, HOT, end)) for end in (RECOVERED, RESIDUAL)]
    # Independent row contrast route. The common additive drift is only
    # eliminated under the paper model of shared additive coefficient on both channels.
    assert (d0, d1) == ((103 - 83) - (100 - 80), (95 - 83) - (100 - 80)) == (0, -8)
    assert 84 == HOT[2]  # The raw in-window comparison is identical in both worlds.
    assert (comparison(d0, F(2)), comparison(d1, F(2))) == (
        "COMPATIBLE_WITH_ZERO", "ZERO_OUTSIDE_ASSUMED_INTERVAL")
    assert comparison(d1, 8) == "COMPATIBLE_WITH_ZERO"
    assert comparison(d1, None) == "UNKNOWN"
    assert matched((BASE, HOT)) is None
    assert matched((BASE, ("revisit", "warm", 95, 83))) is None
    assert matched((BASE, ("revisit", "cool", 95, None))) is None
    assert matched((BASE, BASE, RESIDUAL)) is None
    print("PASS: shared hot point, matched return net 0/-8, equal boundary, missing and mismatched conditions")
    print("Synthetic proxy only; no true magnetic state, rating, qualification or real procedure.")


if __name__ == "__main__":
    verify()
