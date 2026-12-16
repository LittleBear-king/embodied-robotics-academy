"""WM026: exact time relations for fictional exhibit slides and paper labels."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
from math import ceil, floor


@dataclass(frozen=True)
class W:
    lo: int
    hi: int

    def validate(self):
        if type(self.lo) is not int or type(self.hi) is not int or self.lo > self.hi:
            raise ValueError("invalid closed integer window")


@dataclass(frozen=True)
class Frame:
    epoch: str
    samples: W
    arrival: int  # Arbitrary paper arrival mark, not used for pairing.


@dataclass(frozen=True)
class Ledger:
    epoch: str
    edges: tuple[W, ...]
    text: tuple[str, ...]  # Segment text; identity remains the index.


def require(value, context):
    if not value:
        raise RuntimeError(context)


def validate(frame, ledger):
    if not (type(frame.epoch) is str and frame.epoch and
            type(ledger.epoch) is str and ledger.epoch):
        raise ValueError("invalid epoch")
    frame.samples.validate()
    if type(frame.arrival) is not int:
        raise ValueError("invalid arrival mark")
    if len(ledger.text) != len(ledger.edges) + 1 or not all(
            type(x) is str and x for x in ledger.text):
        raise ValueError("invalid segment texts")
    for edge in ledger.edges:
        edge.validate()
    for left, right in zip(ledger.edges, ledger.edges[1:]):
        if left.hi >= right.lo:
            raise ValueError("effect windows must be strictly ordered")


def algebra(frame, ledger):
    validate(frame, ledger)
    if frame.epoch != ledger.epoch:
        return None
    l, r = frame.samples.lo, frame.samples.hi
    found = []
    for segment in range(len(ledger.text)):
        start = l if segment == 0 else max(l, ledger.edges[segment - 1].lo)
        end = r if segment == len(ledger.edges) else min(r, ledger.edges[segment].hi - 1)
        if start <= end:
            found.append(segment)
    return tuple(found)


def enumeration(frame, ledger):
    validate(frame, ledger)
    if frame.epoch != ledger.epoch:
        return None
    found = set()
    for cuts in product(*(range(w.lo, w.hi + 1) for w in ledger.edges)):
        for stamp in range(frame.samples.lo, frame.samples.hi + 1):
            segment = sum(stamp >= cut for cut in cuts)
            found.add(segment)
    return tuple(sorted(found))


def classify(ids):
    if ids is None:
        return "epoch-mismatch"
    if len(ids) == 1:
        return "stable"
    if not ids:
        return "invalid"
    return "ambiguous"


def conservative_map(lo, hi, rate, offset, error):
    """Optional paper-only positive affine map with an absolute error allowance."""
    if not all(type(v) is Q for v in (lo, hi, rate, offset, error)):
        raise ValueError("rational inputs required")
    if lo > hi or rate <= 0 or error < 0:
        raise ValueError("inconsistent affine map")
    return W(floor(rate * lo + offset - error), ceil(rate * hi + offset + error))


def rejected(thunk):
    try:
        thunk()
    except ValueError:
        return
    raise RuntimeError("invalid witness accepted")


def main():
    ledger = Ledger("paper-A", (W(4, 6), W(9, 10)), ("blue", "amber", "blue"))
    test = (
        (Frame("paper-A", W(0, 3), 999), (0,)),
        (Frame("paper-A", W(3, 4), -3), (0, 1)),
        (Frame("paper-A", W(5, 5), 2), (0, 1)),
        (Frame("paper-A", W(6, 6), -20), (1,)),
        (Frame("paper-A", W(6, 8), 17), (1,)),
        (Frame("paper-A", W(8, 9), 1), (1, 2)),
        (Frame("paper-A", W(4, 10), 3), (0, 1, 2)),
        (Frame("paper-A", W(10, 11), 42), (2,)),
        (Frame("paper-B", W(6, 8), 17), None),
    )
    for frame, expected in test:
        a, b = algebra(frame, ledger), enumeration(frame, ledger)
        require(a == b == expected, repr(frame))
        swapped = Frame(frame.epoch, frame.samples, -frame.arrival + 438)
        require(algebra(swapped, ledger) == expected, "arrival not scientific time")
        print(frame.epoch, frame.samples, classify(a), a)

    mapped = conservative_map(Q(10, 3), Q(11, 3), Q(3, 2), Q(1, 4), Q(1, 2))
    require(mapped == W(4, 7), "affine outer integer envelope")
    require(algebra(Frame("paper-A", mapped, 0), ledger) == (0, 1), "mapping widens attribution")
    rejected(lambda: algebra(Frame("paper-A", W(7, 6), 0), ledger))
    rejected(lambda: algebra(Frame("paper-A", W(False, 2), 0), ledger))
    rejected(lambda: algebra(Frame("paper-A", W(1, 2), 0),
                              Ledger("paper-A", (W(3, 5), W(5, 6)), ("a", "b", "c"))))
    rejected(lambda: conservative_map(Q(1), Q(2), Q(-1), Q(0), Q(0)))

    edges = tuple(W(a, b) for a in range(6) for b in range(a, 6))
    frames = tuple(W(a, b) for a in range(-1, 7) for b in range(a, 7))
    collections = ((), *((edge,) for edge in edges),
                   *((first, second) for first, second in product(edges, repeat=2)
                     if first.hi < second.lo))
    size = 0
    for cuts, samples in product(collections, frames):
        l = Ledger("paper-A", cuts, tuple("blue" for _ in range(len(cuts) + 1)))
        f = Frame("paper-A", samples, 5)
        require(algebra(f, l) == enumeration(f, l), repr((cuts, samples)))
        size += 1
    print("outward map:", mapped, "paired interval cases:", size)


if __name__ == "__main__":
    main()
