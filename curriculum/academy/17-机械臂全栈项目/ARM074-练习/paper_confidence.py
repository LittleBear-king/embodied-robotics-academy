"""Pure synthetic classification versus task-plane residual accounting."""
from dataclasses import dataclass
from fractions import Fraction as F


def exact(x):
    if type(x) not in (int, F):
        raise ValueError("exact paper quantity required")
    return F(x)


@dataclass(frozen=True)
class PaperRow:
    score: F
    identity: bool | None
    residual: F | None


@dataclass(frozen=True)
class Counts:
    total: int
    identity_yes: int
    identity_known: int
    geometric_known: int
    joint_yes: int
    joint_no: int
    joint_unknown: int


def tally(rows, score_floor, tolerance):
    floor, tol = map(exact, (score_floor, tolerance))
    if not 0 <= floor <= 1 or tol < 0:
        raise ValueError("outside worksheet contract")
    total = cy = ck = gk = jy = jn = ju = 0
    for row in rows:
        s = exact(row.score)
        if not 0 <= s <= 1 or (row.identity is not None and type(row.identity) is not bool):
            raise ValueError("invalid paper row")
        error = exact(row.residual) if row.residual is not None else None
        if s < floor:
            continue
        total += 1
        if row.identity is not None:
            ck += 1
        if row.identity is True:
            cy += 1
            if error is not None:
                gk += 1
                if abs(error) <= tol:
                    jy += 1
                else:
                    jn += 1
            else:
                ju += 1
        elif row.identity is False:
            jn += 1
        else:
            ju += 1
    return Counts(total, cy, ck, gk, jy, jn, ju)
