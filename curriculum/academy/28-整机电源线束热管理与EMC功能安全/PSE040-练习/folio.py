"""Subset-minimal conflicts in entirely fictional classroom folios."""
from itertools import combinations, product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(worlds, cards):
    require(bool(worlds), "no-worlds")
    require(bool(cards), "no-cards")
    require(all(span <= worlds for span in cards), "undeclared-world")


def subsets(n):
    return (s for k in range(n + 1) for s in combinations(range(n), k))


def staged(worlds, cards):
    validate(worlds, cards)
    found = []
    for ids in subsets(len(cards)):
        item = frozenset(ids)
        if any(core <= item for core in found):
            continue
        feasible = set(worlds)
        for i in ids:
            feasible.intersection_update(cards[i])
        if not feasible:
            found.append(item)
    return frozenset(found)


def independently_omit(worlds, cards):
    validate(worlds, cards)

    def witness(ids):
        return any(all(w in cards[i] for i in ids) for w in worlds)

    out = []
    for ids in subsets(len(cards)):
        if witness(ids):
            continue
        if all(witness(ids[:j] + ids[j+1:]) for j in range(len(ids))):
            out.append(frozenset(ids))
    return frozenset(out)


def test():
    n = 0
    for size in range(1, 4):
        worlds = set(range(size))
        alternatives = [set(s) for s in subsets(size)]
        for k in range(1, 5):
            for cards in product(alternatives, repeat=k):
                x = staged(worlds, cards)
                require(x == independently_omit(worlds, cards), "core-mismatch")
                n += 1
    worlds = {0, 1, 2}
    require(staged(worlds, ({0, 1}, {1, 2}, {0, 2})) == {frozenset({0, 1, 2})}, "three-way")
    cores = staged(worlds, ({0}, {1}, {0, 1}, {2}))
    require({len(x) for x in cores} == {2}, "many-cores")
    for worlds, cards, reason in ((set(), [{0}], "no-worlds"),
                                  ({0}, [], "no-cards"),
                                  ({0}, [{1}], "undeclared-world")):
        for f in (staged, independently_omit):
            try:
                f(worlds, cards)
            except ValueError as exc:
                require(str(exc) == reason, "wrong-reason")
            else:
                raise RuntimeError("inadmissible classroom folio")
    print(f"fictional folios: {n}; worked conflicts: 2; negative inputs: 3")


if __name__ == "__main__":
    test()
