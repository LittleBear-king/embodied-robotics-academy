from fractions import Fraction
from itertools import product


def checked(cards, segments):
    ids = [ident for ident, _ in cards]
    if len(set(ids)) != len(ids) or any(s < 0 for _, s in cards):
        raise ValueError("bad cards")
    end = 0
    names = set()
    for name, lo, hi, start, p, q, kind in segments:
        if (name in names or lo != end or hi <= lo or start < 0 or q <= 0
                or (kind == "run" and p <= 0)
                or (kind == "hold" and p != 0)
                or kind not in ("run", "hold")):
            raise ValueError("bad segments")
        names.add(name)
        end = hi


def by_card(cards, segments):
    checked(cards, segments)
    rows = []
    for name, lo, hi, start, p, q, kind in segments:
        if kind == "hold":
            continue
        for ident, s in cards:
            num = (s - start) * q
            if 0 <= num < (hi - lo) * p:
                rows.append((lo + num // p, s, ident, name))
    return sorted(rows)


def by_bin(cards, segments):
    checked(cards, segments)
    rows = []
    for name, lo, hi, start, p, q, kind in segments:
        if kind == "hold":
            continue
        for r in range(lo, hi):
            left = start + Fraction((r - lo) * p, q)
            right = left + Fraction(p, q)
            rows.extend((r, s, ident, name)
                        for ident, s in cards if left <= s < right)
    return sorted(rows)


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


def rejects(cards, segments):
    try:
        by_card(cards, segments)
    except ValueError:
        return
    raise RuntimeError("bad input accepted")


cards = [("F", 2), ("C", 4), ("A", 5), ("B", 5), ("G", 7),
         ("T", 8), ("W", 9), ("Z", 12)]
segments = [("I", 0, 4, 2, 2, 3, "run"), ("II", 4, 6, 5, 0, 1, "hold"),
            ("III", 6, 8, 8, 2, 1, "run"), ("IV", 8, 10, 4, 1, 1, "run")]
wanted = [(0, 2, "F", "I"), (3, 4, "C", "I"), (6, 8, "T", "III"),
          (6, 9, "W", "III"), (8, 4, "C", "IV"), (9, 5, "A", "IV"),
          (9, 5, "B", "IV")]
require(by_card(cards, segments), wanted, "hand oracle")
require(by_bin(cards, segments), wanted, "independent hand oracle")
require(by_card([], segments), [], "empty cards")
require(by_card(cards, []), [], "empty plan")

cases = 0
base = [(f"C{i}", i) for i in range(8)] + [("D", 2)]
for length, start, p, q, pause, restart, mask in product(
        range(1, 5), range(3), range(1, 4), range(1, 4),
        range(2), range(3), range(2)):
    book = base if mask else [card for card in base if card[1] % 2 == 0]
    second = length + pause
    plan = [("L", 0, length, start, p, q, "run")]
    if pause:
        plan.append(("H", length, second, 2, 0, 1, "hold"))
    plan.append(("R", second, second + 2, restart, 1, 1, "run"))
    actual = by_card(book, plan)
    require(actual, by_bin(book, plan), "membership")
    require(by_card(book[::-1], plan), actual, "permutation")
    require(len({(row[2], row[3]) for row in actual}), len(actual), "unique")
    cases += 1

bad = [
    ("X", 0, 2, 0, 1, 0, "run"), ("X", 0, 2, 0, 0, 1, "run"),
    ("X", 0, 2, 0, 1, 1, "hold"), ("X", 1, 2, 0, 1, 1, "run"),
    ("X", 0, 0, 0, 1, 1, "run"), ("X", 0, 2, -1, 1, 1, "run"),
    ("X", 0, 2, 0, 1, 1, "unknown"),
]
for row in bad:
    rejects(cards, [row])
rejects([("X", 0), ("X", 1)], segments)
rejects([("X", -1)], segments)
rejects(cards, [("X", 0, 2, 0, 1, 1, "run"),
                ("X", 2, 3, 0, 1, 1, "run")])

for r, s, ident, name in wanted:
    print(f"{name} r={r} s={s} card={ident}")
print(f"matrix={cases} hand=2 empty=2 rejection=10")
