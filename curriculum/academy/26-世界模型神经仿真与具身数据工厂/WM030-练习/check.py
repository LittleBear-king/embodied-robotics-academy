"""WM030: frozen observation comparators for fictional paper tiles."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class Row:
    epoch: str
    tick: int
    truth: int
    seen: bool
    flip: bool


MAIN = (
    Row("A", 0, 0, True, False),
    Row("A", 1, 1, False, True),
    Row("A", 2, 1, True, True),
    Row("A", 3, 0, False, False),
    Row("A", 6, 1, False, True),
    Row("B", 0, 1, False, False),
    Row("B", 1, 1, True, False),
    Row("B", 2, 0, False, True),
    Row("B", 4, 0, True, True),
    Row("B", 5, 0, False, False),
)
NAMES = ("truth-audit", "clean-masked", "flip-unmasked", "raw", "hold-raw", "constant-zero")


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def validate(rows):
    old_epoch = None
    old_tick = None
    ended = set()
    for r in rows:
        if (type(r.epoch) is not str or not r.epoch or type(r.tick) is not int or r.tick < 0
                or type(r.truth) is not int or r.truth not in (0, 1)
                or type(r.seen) is not bool or type(r.flip) is not bool):
            raise ValueError("bad fixture fields")
        if old_epoch != r.epoch:
            if r.epoch in ended:
                raise ValueError("epoch reentered")
            if old_epoch is not None:
                ended.add(old_epoch)
            old_tick = None
        if old_tick is not None and r.tick <= old_tick:
            raise ValueError("tick not increasing")
        old_epoch, old_tick = r.epoch, r.tick


def stream(rows, limit=2):
    validate(rows)
    out = []
    epoch, last_value, last_tick = None, None, None
    for r in rows:
        if r.epoch != epoch:
            epoch, last_value, last_tick = r.epoch, None, None
        clean = r.truth if r.seen else None
        flipped = r.truth ^ r.flip
        raw = flipped if r.seen else None
        if raw is not None:
            last_value, last_tick = raw, r.tick
        held = last_value if last_tick is not None and r.tick - last_tick <= limit else None
        out.append((r.truth, clean, flipped, raw, held, 0))
    return tuple(out)


def lookup(rows, limit=2):
    # Stateless audit: search the preceding input prefix, never use stream state.
    validate(rows)
    outputs = []
    for i, r in enumerate(rows):
        unseen, seen = None, r.truth
        gated_truth = seen if r.seen else unseen
        value = (1 - r.truth) if r.flip else r.truth
        raw_value = value if r.seen else unseen
        candidates = [h for h in rows[:i + 1] if h.epoch == r.epoch and h.seen
                      and 0 <= r.tick - h.tick <= limit]
        h = max(candidates, key=lambda prev: prev.tick) if candidates else None
        back_reference = None if not h else 1 - h.truth if h.flip else h.truth
        outputs.append((r.truth, gated_truth, value, raw_value, back_reference, 0))
    return tuple(outputs)


def score(rows, columns, j, *, only_seen=None):
    indices = [i for i, r in enumerate(rows) if only_seen is None or r.seen == only_seen]
    issued = [i for i in indices if columns[i][j] is not None]
    count, hits = len(issued), sum(columns[i][j] == rows[i].truth for i in issued)
    coverage = F(count, len(indices)) if indices else None
    error = F(count - hits, count) if count else None
    return len(indices), count, hits, coverage, error


def paired(rows, columns, x, y):
    # pairs: common rows, both right, only x right, only y right, both wrong
    pair_counts = Counter()
    for r, candidate in zip(rows, columns):
        a, b = candidate[x], candidate[y]
        if a is None or b is None:
            continue
        pair_counts[a == r.truth, b == r.truth] += 1
    return (sum(pair_counts.values()), pair_counts[True, True], pair_counts[True, False],
            pair_counts[False, True], pair_counts[False, False])


def rejects(rows):
    for method in (stream, lookup):
        try:
            method(rows)
        except ValueError:
            continue
        raise RuntimeError("invalid order escaped")


def main():
    observed = stream(MAIN)
    require(observed == lookup(MAIN), "main independent trace")
    expected = (
        (10, 10, 10, F(1), F(0)),
        (10, 4, 4, F(2, 5), F(0)),
        (10, 10, 5, F(1), F(1, 2)),
        (10, 4, 2, F(2, 5), F(1, 2)),
        (10, 8, 3, F(4, 5), F(5, 8)),
        (10, 10, 5, F(1), F(1, 2)),
    )
    for j, name in enumerate(NAMES):
        s = score(MAIN, observed, j)
        require(s == expected[j], name)
        print(name, s)
    require(paired(MAIN, observed, 1, 3) == (4, 2, 2, 0, 0), "matched clean/raw")
    require(paired(MAIN, observed, 3, 4) == (4, 2, 0, 0, 2), "matched raw/hold")
    require(score(MAIN, observed, 4, only_seen=False) == (6, 4, 1, F(2, 3), F(3, 4)),
            "hold on hidden rows")
    require(score(MAIN, observed, 3, only_seen=False)[4] is None, "undefined empty support")
    require(observed[4][4] is None and observed[5][4] is None, "age and reset")
    require(observed[1][3] is None and observed[1][2] == 0, "mask not zero-fill")
    # At age exactly 2 hold is allowed; at age 3 it is not.
    expiry = (Row("edge", 1, 1, True, False), Row("edge", 3, 0, False, True),
              Row("edge", 4, 1, False, False))
    require(stream(expiry) == lookup(expiry) and [a[4] for a in stream(expiry)] == [1, 1, None],
            "age boundary")
    rejects((MAIN[0], MAIN[0]))
    rejects((MAIN[1], MAIN[0]))
    rejects((MAIN[0], MAIN[5], MAIN[1]))
    rejects((Row("A", False, 0, True, False),))

    size = 0
    triples = tuple(product((0, 1), repeat=3))
    for truth, mask, flips, clocks in product(triples, triples, triples, ((0, 1, 2), (0, 2, 5))):
        front = tuple(Row("X", clocks[i], truth[i], bool(mask[i]), bool(flips[i]))
                      for i in range(3))
        back = tuple(Row("Y", clocks[i], truth[2 - i], bool(mask[2 - i]), bool(flips[i]))
                     for i in range(3))
        case = front + back
        require(stream(case) == lookup(case), "generated trace mismatch")
        size += 1

    print("matched clean/raw, raw/hold:", paired(MAIN, observed, 1, 3), paired(MAIN, observed, 3, 4))
    print("paired hidden hold:", score(MAIN, observed, 4, only_seen=False))
    print("generated twin-epoch schedules:", size, "; trace rows:", size * 6)


if __name__ == "__main__":
    main()
