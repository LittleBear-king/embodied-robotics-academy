"""Paper-grid evidence only. All cells, roles, and claims are fictional."""
from itertools import product

CELLS = ("A", "B", "C")
SOURCES = ("red slip", "blue slip")
TAGS = ("absent", "present", "unmeasured")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def validate(rows, query):
    seen = set()
    for source, cell, tag in rows:
        need(source in SOURCES and cell in CELLS, "unknown key")
        need(tag in TAGS, "unknown observation tag")
        need((source, cell) not in seen, "duplicate observation key")
        seen.add((source, cell))
    need(len(set(query)) == len(query) and all(c in CELLS for c in query),
         "invalid query")


def by_sets(rows, query):
    validate(rows, query)
    absent = {c for _, c, t in rows if t == "absent"}
    present = {c for _, c, t in rows if t == "present"}
    conflicts = tuple(sorted(absent & present))
    if conflicts:
        return ("contradiction", conflicts)
    unknown = set(CELLS) - (absent | present)
    q = set(query)
    lower = len(present & q)
    upper = lower + len(unknown & q)
    return ("compatible", lower, upper, 2 ** len(unknown))


def by_model_search(rows, query):
    validate(rows, query)
    counts = []
    for state in product((False, True), repeat=len(CELLS)):
        grid = dict(zip(CELLS, state))
        if all(tag == "unmeasured" or grid[cell] == (tag == "present")
               for _, cell, tag in rows):
            counts.append(sum(grid[cell] for cell in query))
    if counts:
        return ("compatible", min(counts), max(counts), len(counts))
    conflicts = []
    for cell in CELLS:
        if not any(all(c != cell or t == "unmeasured" or x == (t == "present")
                       for _, c, t in rows) for x in (False, True)):
            conflicts.append(cell)
    return ("contradiction", tuple(conflicts))


def reject(rows, query, expected):
    for solve in (by_sets, by_model_search):
        try:
            solve(rows, query)
        except ValueError as err:
            need(str(err) == expected, "unexpected diagnostic")
        else:
            raise RuntimeError("invalid packet accepted")


def main():
    sample = [("red slip", "A", "present"), ("red slip", "B", "absent"),
              ("blue slip", "C", "unmeasured")]
    for solve in (by_sets, by_model_search):
        need(solve(sample, CELLS) == ("compatible", 1, 2, 2), "base hand check")
        need(solve(sample[:-1], CELLS) == solve(sample, CELLS), "no-claim neutrality")
        agree = sample + [("blue slip", "A", "present")]
        need(solve(agree, CELLS) == solve(sample, CELLS), "agreement multiplied models")
        conflict = sample + [("blue slip", "A", "absent")]
        need(solve(conflict, ("C",)) == ("contradiction", ("A",)),
             "query masked global contradiction")
        need(solve([], ()) == ("compatible", 0, 0, 8), "empty query versus grid")
    reject(sample + sample[:1], CELLS, "duplicate observation key")
    reject(sample + [("other slip", "C", "absent")], CELLS, "unknown key")
    reject(sample + [("red slip", "D", "absent")], CELLS, "unknown key")
    reject(sample + [("red slip", "C", "rendered")], CELLS, "unknown observation tag")
    reject(sample, ("A", "A"), "invalid query")
    reject(sample, ("D",), "invalid query")
    keys = tuple(product(SOURCES, CELLS))
    queries = [tuple(c for c, use in zip(CELLS, bits) if use)
               for bits in product((False, True), repeat=len(CELLS))]
    count = 0
    for vals in product((None, *TAGS), repeat=len(keys)):
        rows = [(*key, v) for key, v in zip(keys, vals) if v is not None]
        for query in queries:
            need(by_sets(rows, query) == by_model_search(rows[::-1], query),
                 "closed form and enumeration differ")
            count += 1
    print("finite_cases", count)
    print("format_negatives", 6)
    print("worked_cases", 5)
    print("whole_grid_bounds", by_sets(sample, CELLS)[1:3])


if __name__ == "__main__":
    main()
