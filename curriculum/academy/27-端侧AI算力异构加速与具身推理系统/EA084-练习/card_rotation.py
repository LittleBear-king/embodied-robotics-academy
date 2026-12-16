from collections import Counter
from itertools import product

EXAMPLE = (("A", "B", "C"), ("D", "E", "F"))
WANTED = (("D", "A"), ("E", "B"), ("F", "C"))


def shape(table):
    if not table or not table[0]:
        raise ValueError("empty paper")
    width = len(table[0])
    if any(len(row) != width for row in table):
        raise ValueError("uneven paper")
    if any(type(cell) is not str or len(cell) != 1 for row in table for cell in row):
        raise ValueError("not a single paper symbol")
    return len(table), width


def reflected_lookup(table):
    h, w = shape(table)
    return tuple(tuple(table[h - 1 - col][row] for col in range(h))
                 for row in range(w))


def flat_place(table):
    h, w = shape(table)
    cells = tuple(cell for row in table for cell in row)
    placed = [None] * (h * w)
    for i, cell in enumerate(cells):
        row, col = divmod(i, w)
        slot = col * h + (h - 1 - row)
        if not 0 <= slot < len(placed) or placed[slot] is not None:
            raise RuntimeError("invalid paper placement")
        placed[slot] = cell
    if None in placed:
        raise RuntimeError("hole in paper")
    return tuple(tuple(placed[i:i + h]) for i in range(0, len(placed), h))


def counts(table):
    return Counter(cell for row in table for cell in row)


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


require(reflected_lookup(EXAMPLE), WANTED, "hand corners lookup")
require(flat_place(EXAMPLE), WANTED, "hand corners flat")
require(reflected_lookup((("A", "B", "C"),)), (("A",), ("B",), ("C",)), "single row")
require(flat_place((("A",), ("B",), ("C",))), (("C", "B", "A"),), "single col")

cases = 0
for h, w in product(range(1, 4), repeat=2):
    for cells in product("RB", repeat=h * w):
        table = tuple(tuple(cells[i:i+w]) for i in range(0, h*w, w))
        out = reflected_lookup(table)
        require(out, flat_place(table), "dual reference")
        require(shape(out), (w, h), "shape witness")
        require(counts(out), counts(table), "symbol ledger")
        twice = flat_place(out)
        require(twice, tuple(row[::-1] for row in table[::-1]), "two turns")
        require(flat_place(reflected_lookup(twice)), table, "four turns")
        cases += 1

bad = [(), ((),), (("A",), ("B", "C")), (("AB",),), ((1,),)]
checks = 0
for source in bad:
    for route in (reflected_lookup, flat_place):
        try:
            route(source)
        except ValueError:
            checks += 1
            continue
        raise RuntimeError("bad shape escaped")

print("input", *("".join(row) for row in EXAMPLE))
print("clockwise", *("".join(row) for row in WANTED))
print(f"matrices={cases} invalid_path_checks={checks}")
print("paper_contract=verified accelerator_path=not_run")
