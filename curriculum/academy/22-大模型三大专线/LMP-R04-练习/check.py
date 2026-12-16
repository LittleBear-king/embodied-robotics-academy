IDS = frozenset("ABCDEFG")
rows = list(zip("ABCDEFG", ["0011", "0111", "1010", "0001", "1100", "0000", "0001"]))


def summarize(table):
    got = {}
    for key, marks in table:
        if key not in IDS or key in got or len(marks) != 4 or set(marks) - {"0", "1"}:
            raise ValueError("row")
        got[key] = tuple(map(int, marks))
    if got.keys() != IDS:
        raise ValueError("cohort")
    cols = tuple(map(sum, zip(*got.values())))
    a, b, c, d = cols
    paths = (c - a, d - c, b - a, d - b)
    interactions = tuple(sum(bits[i] * sign for i, sign in enumerate((1, -1, -1, 1)))
                         for _, bits in sorted(got.items()))
    return cols, paths, interactions


def need(ok):
    if not ok:
        raise RuntimeError("failed")


cols, paths, inter = summarize(rows)
need(cols == (2, 2, 3, 4))
need(paths == (1, 1, 0, 2))
need(inter == (0, -1, 0, 1, 0, 0, 1))
need(summarize(rows[::-1]) == (cols, paths, inter))
need(sum(paths[:2]) == sum(paths[2:]) == cols[3] - cols[0])
need(sum(inter) == paths[1] - paths[2] == paths[3] - paths[0])
for label, seq in [
    ("missing", rows[1:]), ("same-count-duplicate", rows[:-1] + rows[:1]),
    ("missing-cell", [("A", "001"), *rows[1:]]),
    ("unknown-identity", [("X", "0011"), *rows[1:]]),
]:
    try:
        summarize(seq)
    except ValueError:
        print(label, "rejected")
    else:
        raise RuntimeError(label)
print("totals", *cols)
print("paths", *paths)
print("row-interactions", *inter)
print("aggregate-interaction", sum(inter))
