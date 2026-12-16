"""Fictional museum placard assignment. No connector or equipment data."""
from itertools import permutations
import json

SLOTS = ("entry", "east", "west")
DEFAULT = (
    ("plain", frozenset(("entry", "east"))),
    ("catalogue", frozenset(("entry", "west"))),
    ("edition", frozenset(("east",))),
)


def exhaustive(slots, cards):
    edge = dict(cards)
    return sorted(path for path in permutations(edge, len(slots))
                  if all(s in edge[c] for s, c in zip(slots, path)))


def search(slots, cards):
    out = []
    def visit(index, prefix, available):
        if index == len(slots):
            out.append(prefix)
            return
        for i, (name, allowed) in enumerate(available):
            if slots[index] in allowed:
                visit(index + 1, prefix + (name,), available[:i] + available[i + 1:])
    visit(0, (), cards)
    return sorted(out)


def main():
    cases = (
        ("unique", SLOTS, DEFAULT, [("plain", "edition", "catalogue")]),
        ("competition", SLOTS, DEFAULT[:2] + (("edition", frozenset()),), []),
        ("multiple", ("entry", "east"), (
            ("A", frozenset(("entry", "east"))),
            ("B", frozenset(("entry", "east")))), [("A", "B"), ("B", "A")]),
        ("missing_scope", ("unknown",), DEFAULT, []),
        ("empty", (), DEFAULT, [()]),
    )
    out = {}
    for name, slots, cards, expected in cases:
        if exhaustive(slots, cards) != expected or search(slots, cards) != expected:
            raise RuntimeError(name)
        out[name] = expected
    for mask in range(1 << 9):
        cards = tuple((name, frozenset(s for j, s in enumerate(SLOTS)
                      if mask & (1 << (3 * i + j))))
                      for i, (name, _) in enumerate(DEFAULT))
        if exhaustive(SLOTS, cards) != search(SLOTS, cards):
            raise RuntimeError(mask)
    print(json.dumps({"cases": out, "crosscheck": 512}, sort_keys=True))


if __name__ == "__main__":
    main()
