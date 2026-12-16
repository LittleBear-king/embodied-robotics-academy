from fractions import Fraction

BOWLS = {"a": (1, 3, 5), "b": (7, 7), "c": (2,)}
ORDER = tuple(BOWLS)

def tape(seed, count):
    result = []
    for _ in range(count):
        seed = (3 * seed + 1) % 17
        result.append(seed)
    return result

def pick(draws, order=ORDER):
    return [order[t % len(order)] for t in draws]

def average(cards):
    if not cards:
        raise ValueError("empty cards")
    return Fraction(sum(cards), len(cards))

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

draws = tape(2, 5)
check("fixed-tape", draws, [7, 5, 16, 15, 12])
check("replay", tape(2, 5), draws)
check("other-seed", tape(3, 5), [10, 14, 9, 11, 0])
chosen = pick(draws)
check("chosen", chosen, ["b", "c", "b", "a", "a"])
check("changed-order", pick(draws, ORDER[::-1]), ["b", "a", "b", "c", "c"])
check("distinct-bowls", sorted(set(chosen)), ["a", "b", "c"])
check("equal-bowl", average([average(v) for v in BOWLS.values()]), Fraction(4))
check("equal-card", average([n for v in BOWLS.values() for n in v]), Fraction(25, 6))
check("repeat-is-not-new-bowl", len(set(chosen + ["b"])), 3)
check("short-prefix", tape(2, 3), draws[:3])
