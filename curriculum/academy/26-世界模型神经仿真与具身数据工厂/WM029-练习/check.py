"""WM029: purely fictional alphabet adjacency, no geometric contact dynamics."""
from dataclasses import dataclass
from itertools import combinations, product

SLOTS = frozenset(range(4))
TILES = ("A", "B", "C")
PAIRS = tuple(combinations(TILES, 2))
UNKNOWN = "?"
ABSENT = None
TRAN = {
    (False, False): "clear",
    (False, True): "enter",
    (True, False): "exit",
    (True, True): "stay",
}


@dataclass(frozen=True)
class Card:
    era: str
    tick: int
    places: tuple


MAIN = (
    Card("X", 0, (0, 2, 3)),
    Card("X", 1, (0, 1, 3)),
    Card("X", 2, (0, 1, 3)),
    Card("X", 3, (0, UNKNOWN, 1)),
    Card("X", 4, (1, UNKNOWN, 3)),
    Card("X", 5, (1, 2, 3)),
    Card("X", 7, (1, 0, 3)),
    Card("X", 8, (1, ABSENT, 3)),
    Card("Y", 0, (1, 2, 3)),
    Card("Y", 1, (1, 2, UNKNOWN)),
    Card("Y", 2, (1, ABSENT, 0)),
)


def need(condition, clue):
    if not condition:
        raise RuntimeError(clue)


def check_card(c):
    if (type(c.era) is not str or not c.era or type(c.tick) is not int or c.tick < 0
            or type(c.places) is not tuple or len(c.places) != len(TILES)):
        raise ValueError("invalid card identity/shape")
    known = []
    for p in c.places:
        if p is ABSENT or (type(p) is str and p == UNKNOWN):
            continue
        if type(p) is not int or p not in SLOTS:
            raise ValueError("invalid placement")
        known.append(p)
    if len(known) != len(set(known)):
        raise ValueError("known placements collide")


def check_order(cards):
    eras = set()
    old = None
    for c in cards:
        check_card(c)
        if old is not None and c.era == old.era:
            if c.tick <= old.tick:
                raise ValueError("non-increasing tick")
        else:
            if c.era in eras:
                raise ValueError("era reentered")
            eras.add(c.era)
        old = c


def local_pair_domain(c):
    occupied = frozenset(p for p in c.places if type(p) is int)
    free = tuple(sorted(SLOTS - occupied)) + (ABSENT,)
    candidates = {t: free if p == UNKNOWN else (p,) for t, p in zip(TILES, c.places)}
    answer = []
    for a, b in PAIRS:
        answer.append(frozenset(x is not ABSENT and y is not ABSENT and abs(x - y) == 1
                                for x, y in product(candidates[a], candidates[b])
                                if x is ABSENT or y is ABSENT or x != y))
    return tuple(answer)


def whole_graph_domain(c):
    # Independent reference: generate whole cards, then read adjacent positions.
    out = [set() for _ in PAIRS]
    for pts in product((ABSENT, 0, 1, 2, 3), repeat=3):
        if any(source != "?" and x != source for x, source in zip(pts, c.places)):
            continue
        live = [x for x in pts if x is not None]
        if len(set(live)) != len(live):
            continue
        position_to_tile = {x: t for t, x in zip(TILES, pts) if x is not None}
        edges = {tuple(sorted((position_to_tile[j], position_to_tile[j+1])))
                 for j in range(3) if j in position_to_tile and j+1 in position_to_tile}
        for values, pair in zip(out, PAIRS):
            values.add(pair in edges)
    return tuple(frozenset(x) for x in out)


def transition(before, after):
    return frozenset(TRAN[a, b] for a, b in product(before, after))


def reference_transition(before, after):
    # Set-diff interpretation, separate from the table.
    outputs = set()
    for p, q in product(before, after):
        left, right = ({1} if p else set()), ({1} if q else set())
        if right - left:
            outputs.add("enter")
        elif left - right:
            outputs.add("exit")
        elif left & right:
            outputs.add("stay")
        else:
            outputs.add("clear")
    return frozenset(outputs)


def stream(cards, reader, merger):
    check_order(cards)
    out, prev, before = [], None, None
    for card in cards:
        after = reader(card)
        if prev is None or prev.era != card.era:
            records = tuple(("baseline", ()) for _ in PAIRS)
        elif card.tick != prev.tick + 1:
            records = tuple(("gap", ()) for _ in PAIRS)
        else:
            support = (tuple(sorted(merger(a, b))) for a, b in zip(before, after))
            records = tuple((values[0] if len(values) == 1 else "unresolved", values)
                            for values in support)
        out.append((after, records))
        before, prev = after, card
    return tuple(out)


def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise RuntimeError("malformed paper card accepted")


def main():
    a = stream(MAIN, local_pair_domain, transition)
    b = stream(MAIN, whole_graph_domain, reference_transition)
    need(a == b, "trace disagrees")
    labels = tuple(row[1][0][0] for row in a)
    need(labels == ("baseline", "enter", "stay", "exit", "unresolved", "unresolved",
                    "gap", "exit", "baseline", "stay", "exit"), "AB main witness")
    need(a[3][0][0] == frozenset({False}), "unknown B but C blocks only adjacent slot")
    need(a[4][0][0] == frozenset({False, True}), "unknown B, adjacent slots possible")
    need(a[4][1][0][1] == ("clear", "enter"), "unresolved false-to-mixed")
    need(a[5][1][0][1] == ("enter", "stay"), "unknown endpoint did not force new entry")
    need(a[1][1][2][0] == "exit", "other pair changes independently")
    need(a[6][1][0][0] == "gap" and a[8][1][0][0] == "baseline", "gap and epoch")
    rejected(lambda: check_card(Card("B", 0, (0, 0, None))))
    rejected(lambda: check_card(Card("B", 0, (False, None, None))))
    rejected(lambda: check_order((MAIN[0], MAIN[0])))
    rejected(lambda: check_order((MAIN[1], MAIN[0])))
    rejected(lambda: check_order((MAIN[0], MAIN[8], MAIN[1])))

    domains = []
    for places in product((None, UNKNOWN, 0, 1, 2, 3), repeat=3):
        c = Card("T", 0, places)
        try:
            check_card(c)
        except ValueError:
            continue
        d = local_pair_domain(c)
        need(d == whole_graph_domain(c), places)
        domains.append(d)
    total = 0
    for left, right in product(domains, repeat=2):
        for p, q in zip(left, right):
            need(transition(p, q) == reference_transition(p, q), (p, q))
        total += 1
    print("AB labels:", labels)
    print("gap, reset, blocked-unknown, and unresolved witnesses: checked")
    print("valid complete/partial card schemas:", len(domains), "; ordered transitions:", total)


if __name__ == "__main__":
    main()
