from dataclasses import dataclass
from itertools import product
import json


@dataclass(frozen=True)
class Card:
    src: int
    issue: int
    era: int
    score: int
    life: int


def require(ok, text):
    if not ok:
        raise RuntimeError(text)


def snapshot(cards, eras):
    out = []
    for k, era in enumerate(eras):
        candidates = []
        for src in (0, 1):
            history = [c for c in cards if c.src == src and c.era == era and c.issue <= k]
            if not history:
                continue
            c = max(history, key=lambda x: x.issue)
            if k < c.issue + c.life:
                candidates.append(c)
        out.append(max(candidates, key=lambda x: (x.score, x.issue, x.src), default=None))
    return tuple(out)


def event_blocks(cards, eras):
    result = []
    by_tick = {}
    for c in cards:
        by_tick.setdefault(c.issue, []).append(c)
    current = {}
    points = {0, len(eras)}
    for k in range(1, len(eras)):
        if eras[k] != eras[k - 1]:
            points.add(k)
    for c in cards:
        for k in (c.issue, c.issue + c.life):
            if 0 <= k < len(eras):
                points.add(k)
    ordered = sorted(points)
    for start, end in zip(ordered, ordered[1:]):
        for c in by_tick.get(start, ()):
            current[c.era, c.src] = c
        preferred = []
        for src in (0, 1):
            x = current.get((eras[start], src))
            if x is not None and start - x.issue < x.life:
                preferred.append(x)
        if len(preferred) == 2:
            a, b = preferred
            if a.score != b.score:
                choice = a if a.score > b.score else b
            elif a.issue != b.issue:
                choice = a if a.issue > b.issue else b
            else:
                choice = b
        else:
            choice = preferred[0] if preferred else None
        result.extend((choice,) * (end - start))
    return tuple(result)


def main():
    runs = 0
    horizon = 9
    for p, q in product((1, 2, 3), repeat=2):
        for a, b, cut, salt, life in product(
            range(p), range(q), (3, 5, 9), range(5), (1, 2, 4)
        ):
            eras = tuple(int(k >= cut) for k in range(horizon))
            cards = []
            for src, period, phase in ((0, p, a), (1, q, b)):
                for k in range(phase, horizon, period):
                    if (k + 2 * src + salt) % 4 != 0:
                        era = eras[k] if (k + src + salt) % 5 else 0
                        cards.append(Card(src, k, era, (k + salt + src) % 5 - 2,
                                          life + (k % 2)))
            expected = snapshot(cards, eras)
            require(expected == event_blocks(cards, eras), f"replay mismatch {p,q,a,b,cut,salt,life}")
            require(expected == event_blocks(list(reversed(cards)), eras), "order leaked")
            runs += 1

    A, B = Card(0, 0, 0, 0, 1), Card(1, 0, 0, 0, 2)
    old = Card(0, 0, 0, 10, 9)
    fresh = Card(0, 1, 0, -3, 1)
    peer = Card(1, 0, 0, -4, 5)
    later = Card(0, 1, 0, 0, 1)
    tests = (
        (snapshot([A], (0, 0)) == (A, None), "half-open and valid zero"),
        (snapshot([A, B], (0, 0)) == (B, B), "source tiebreak"),
        (snapshot([B, later], (0, 0)) == (B, later), "recency before source"),
        (snapshot([old, fresh, peer], (0, 0, 0)) == (old, fresh, peer), "replacement no revival"),
        (snapshot([old, peer], (0, 1)) == (old, None), "era isolation"),
        (snapshot([later], (0, 0)) == (None, later), "no future leak"),
        (snapshot([], (0, 0)) == (None, None), "empty is not a zero score"),
        (event_blocks([later, B], (0, 0)) == event_blocks([B, later], (0, 0)), "order invariance"),
    )
    for ok, label in tests:
        require(ok, label)
    print(json.dumps({"replays": runs, "controls": len(tests),
                      "checks": ["full_scan", "event_blocks", "reversed_input"],
                      "data": "synthetic_paper"}, sort_keys=True))


if __name__ == "__main__":
    main()
