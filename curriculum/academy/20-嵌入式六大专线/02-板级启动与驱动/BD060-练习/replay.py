"""Replay a tiny fictional dossier, without storing or changing any state."""
from dataclasses import dataclass


_EDITION = "paper-A"


@dataclass(frozen=True)
class Case:
    key: str
    mode: str
    width: int
    start: int
    stop: int
    payload: str
    published: bool

    def __post_init__(self):
        if (not self.key or self.mode not in {"mark", "clear"}
                or any(type(n) is not int for n in (self.width, self.start, self.stop))
                or self.width <= 0 or self.payload not in {"old", "new", "mixed"}
                or type(self.published) is not bool):
            raise ValueError("invalid paper case")


@dataclass(frozen=True)
class Checkpoint:
    edition: str
    case: Case
    cut: int
    prefix: tuple[str, ...]


def evaluate(case):
    start, stop, width = case.start, case.stop, case.width
    if not 0 <= start < stop <= 6:
        return ("case", "geometry-rejected")
    if case.mode == "mark":
        fits = start // width == (stop-1) // width
    else:
        fits = start % width == 0 and stop % width == 0
    if not fits:
        return ("case", "geometry-rejected")
    final = ("candidate-new" if case.payload == "new" else "inconsistent")         if case.published else "candidate-old"
    return ("case", "geometry-accepted", "evidence-reviewed", final)


def checkpoint(case, cut):
    complete = evaluate(case)
    if type(cut) is not int or not 0 <= cut <= len(complete):
        raise ValueError("invalid paper boundary")
    return Checkpoint(_EDITION, case, cut, complete[:cut])


def resume(case, saved):
    if saved.edition != _EDITION or saved.case != case:
        return None
    gold = evaluate(case)
    if (type(saved.cut) is not int or not 0 <= saved.cut <= len(gold)
            or saved.prefix != gold[:saved.cut]):
        return None
    return saved.prefix + gold[saved.cut:]
