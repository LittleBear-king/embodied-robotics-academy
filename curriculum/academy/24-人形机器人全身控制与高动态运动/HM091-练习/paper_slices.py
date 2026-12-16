"""Static fictional card benchmark; all evidence is synthetic and local."""
from collections import Counter
from itertools import combinations, product

VALUES = "+0?"
KEYS = "abcdefghijkl"
ROWS = list(zip(KEYS, ("++0", "+0+", "0++", "++0", "?+0", "0?+",
                       "+??", "?0+", "000", "+00", "0+0", "???")))
COLUMN_MEMBERS = (
    ("abdgj", "cfik", "ehl"),
    ("acdek", "bhij", "fgl"),
    ("bcfh", "adeijk", "gl"),
)
CELLS = tuple("".join(v) for v in product(VALUES, repeat=3))


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def parse(rows):
    result = {}
    for key, state in rows:
        if key in result:
            raise ValueError("duplicate key")
        if key not in KEYS or len(key) != 1:
            raise ValueError("outside universe")
        if len(state) != 3 or any(v not in VALUES for v in state):
            raise ValueError("invalid state")
        result[key] = state
    if set(result) != set(KEYS):
        raise ValueError("missing key")
    return result


def buckets(registry):
    cells = {s: set() for s in CELLS}
    for key, state in registry.items():
        cells[state].add(key)
    return cells


def mask(keys):
    return sum(1 << KEYS.index(k) for k in set(keys))


def unmask(n):
    return {k for i, k in enumerate(KEYS) if n & (1 << i)}


def direct(state, dims):
    return all(state[i] == "+" for i in dims), all(state[i] != "0" for i in dims)


def completions(state, dims):
    candidates = product(*[("+", "0") if v == "?" else (v,) for v in state])
    joined = [all(row[i] == "+" for i in dims) for row in candidates]
    return all(joined), any(joined)


def reject(rows, reason):
    try:
        parse(rows)
    except ValueError as exc:
        need(str(exc) == reason, f"wrong rejection: {exc}")
    else:
        raise RuntimeError("failed to reject " + reason)


def main():
    registry = parse(ROWS)
    cells = buckets(registry)
    ms = [{v: mask(keys) for v, keys in zip(VALUES, col)} for col in COLUMN_MEMBERS]
    for name, members in cells.items():
        ref = unmask(ms[0][name[0]] & ms[1][name[1]] & ms[2][name[2]])
        need(members == ref, f"cell {name}: {sorted(members ^ ref)}")
    need(sum(map(bool, cells.values())) == 11 and len(cells) == 27, "cell coverage")
    dims_all = [s for n in range(4) for s in combinations(range(3), n)]
    domain = 0
    for state, dims in product(CELLS, dims_all):
        need(direct(state, dims) == completions(state, dims), "completion theorem")
        domain += 1
    for dims in dims_all:
        lo = hi = mask(KEYS)
        for i in dims:
            lo &= ms[i]["+"]
            hi &= (ms[i]["+"] | ms[i]["?"])
        from_rows = {k: direct(v, dims) for k, v in registry.items()}
        need(unmask(lo) == {k for k, (yes, _) in from_rows.items() if yes}, "lower")
        need(unmask(hi) == {k for k, (_, maybe) in from_rows.items() if maybe}, "upper")
    dims = (0, 1)
    lo = {k for k, v in registry.items() if direct(v, dims)[0]}
    hi = {k for k, v in registry.items() if direct(v, dims)[1]}
    need(lo == set("ad") and hi == set("adegl"), "fixed paper witnesses")
    a, b = set("abcdefghijk"), set("bcdefghijkl")
    paired = a & b
    need(paired == unmask(mask(a) & mask(b)) == set("bcdefghijk"), "paired keys")
    need((a-b, b-a, paired & lo) == ({"a"}, {"l"}, {"d"}), "paired slice")
    for i, expected in enumerate((4, 4, 4)):
        need(len(paired & unmask(ms[i]["+"])) == expected, "per-view pairing")
    changed = dict(registry)
    changed["a"], changed["j"] = changed["j"], changed["a"]
    need(Counter(changed.values()) == Counter(registry.values()) and
         buckets(changed) != cells, "equal counts with changed members")
    need(direct(registry["l"], dims) == (False, True) and
         direct("000", dims) == (False, False), "unknown coerced to zero")
    reject(ROWS[:-1] + [ROWS[0]], "duplicate key")
    reject(ROWS[:-1], "missing key")
    reject(ROWS[:-1] + [("l", "-00")], "invalid state")
    reject(ROWS[:-1] + [("x", "000")], "outside universe")
    need(a != b and len(a) == len(b), "equal-size score sources trap")
    print(f"roster=12 theoretical_cells=27 occupied=11 completion_checks={domain}")
    print("paired=10 left_only=a right_only=l cite_and_date_certain=ad possible=adegl paired=d")
    print("negative_controls=7 same_count_swap,unknown_zero,duplicate,missing,domain,outsider,unequal_keys")
    print("fictional offline card benchmark only")


if __name__ == "__main__":
    main()
