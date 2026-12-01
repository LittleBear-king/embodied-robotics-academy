"""Synthetic evidence and alternatives only; not a motor calibration routine."""
from dataclasses import dataclass, replace
from fractions import Fraction as F


@dataclass(frozen=True)
class Mark:
    id: str
    session: str
    mechanical_turn: F
    electric_turn: F
    independent: bool = True


DEMO = (
    Mark("reference", "paper", F(0), F(3, 16)),
    Mark("point_a", "paper", F(1, 16), F(5, 16)),
    Mark("point_b", "paper", F(1, 8), F(7, 16)),
    Mark("holdout", "paper", F(3, 16), F(9, 16)),
)


def candidates(rows, *, pairs, session):
    if type(pairs) is not int or pairs <= 0 or not session or len(rows) < 2:
        raise ValueError("incomplete paper model")
    if len({row.id for row in rows}) != len(rows):
        raise ValueError("duplicate witness")
    for row in rows:
        validate(row, session)
    first = rows[0]
    outputs = []
    for polarity in (1, -1):
        offset = (first.electric_turn - polarity*pairs*first.mechanical_turn) % 1
        if all(predict(row.mechanical_turn, pairs, polarity, offset) == row.electric_turn
               for row in rows[1:]):
            outputs.append((polarity, offset))
    return tuple(outputs)


def validate(row, session):
    if (not row.id or row.session != session or not row.independent
            or not isinstance(row.mechanical_turn, F) or not isinstance(row.electric_turn, F)
            or not 0 <= row.electric_turn < 1):
        raise ValueError("unqualified paper witness")


def predict(mechanical_turn, pairs, polarity, offset):
    return (polarity*pairs*mechanical_turn + offset) % 1


def review(rows, holdout, *, pairs=2, session="paper"):
    choices = candidates(rows, pairs=pairs, session=session)
    validate(holdout, session)
    if holdout.id in {r.id for r in rows}:
        raise ValueError("holdout cannot be a reused event")
    if len(choices) != 1:
        return ("inconsistent" if not choices else "ambiguous", choices)
    polarity, offset = choices[0]
    if predict(holdout.mechanical_turn, pairs, polarity, offset) != holdout.electric_turn:
        return ("holdout_conflict", choices)
    return ("one_paper_convention", choices)


if __name__ == "__main__":
    print("PAPER ONLY. No physical calibration or actuation.")
    print(review(DEMO[:3], DEMO[-1]))
    tied = DEMO[0], Mark("other", "paper", F(1,4), F(11,16))
    print(review(tied, DEMO[-1]))
    print(review(DEMO[:3], replace(DEMO[-1], electric_turn=F(11,16))))
