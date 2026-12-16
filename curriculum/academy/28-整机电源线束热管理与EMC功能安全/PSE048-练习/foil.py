"""Reachable scores of wholly fictional paper strips."""
from itertools import product

WORDS = (0, 2, 3)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check(slots, target):
    require(bool(slots), "no-strip")
    require(all(group for group in slots), "empty-slot")
    require(all(x in WORDS for group in slots for x in group), "code")
    require(target >= 0, "target")


def dynamic(slots, target):
    check(slots, target)
    seen = {0}
    for group in slots:
        seen = {old+x for old in seen for x in group}
    return seen


def enumerate_cards(slots, target):
    check(slots, target)
    return {sum(seq) for seq in product(*slots)}


def verdict(seen, target):
    if target not in seen:
        return "excluded"
    return "all" if seen == {target} else "undecided"


def test():
    choices = [tuple(x for i,x in enumerate(WORDS) if flag & (1<<i)) for flag in range(1, 8)]
    n = 0
    for size in range(1, 5):
        for slots in product(choices, repeat=size):
            a, b = dynamic(slots, 0), enumerate_cards(slots, 0)
            require(a == b, "set")
            for target in range(3*size+2):
                require(verdict(a, target) == verdict(b, target), "verdict")
            n += 1
    require(dynamic(((0, 2), (0, 2)), 1) == {0, 2, 4}, "hole")
    require(verdict({0, 2, 4}, 1) == "excluded", "no-witness")
    require(verdict({0, 2, 4}, 2) == "undecided" and verdict({2}, 2) == "all", "contrasts")
    for s, t, why in [((),0,"no-strip"), (((0,),()),0,"empty-slot"),
                      (((1,),),0,"code"), (((2,),),-1,"target")]:
        for f in (dynamic, enumerate_cards):
            try:
                f(s,t)
            except ValueError as exc:
                require(str(exc) == why, "wrong-reason")
            else:
                raise RuntimeError("inadmissible classroom strip")
    print(f"fictional strip choices: {n}; hole/verdict contrasts: 3; negative cases: 4")


if __name__ == "__main__":
    test()
