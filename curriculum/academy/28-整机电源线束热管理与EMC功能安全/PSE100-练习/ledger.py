from fractions import Fraction as F
from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(rows, roster, version, kind, claimed):
    require(type(version) is str and bool(version), "version")
    require(bool(roster) and len(roster) == len(set(roster))
            and all(type(k) is str and k for k in roster), "roster")
    require(all(type(k) is str and k and type(v) is str and v
                and type(score) is int for k, v, score in rows), "row")
    require(kind in ("mean", "sum", "spread") and type(claimed) is F, "claim")


def scanning(rows, roster, version, kind, claimed):
    validate(rows, roster, version, kind, claimed)
    missing, conflicts, selected = [], [], []
    for key in roster:
        vals = {x for k, v, x in rows if k == key and v == version}
        if not vals:
            missing.append(key)
        elif len(vals) > 1:
            conflicts.append(key)
        else:
            selected.append(vals.pop())
    if missing or conflicts:
        return tuple(missing), tuple(conflicts), None, "unresolved"
    if kind == "mean":
        value = F(sum(selected), len(selected))
    elif kind == "sum":
        value = F(sum(selected))
    else:
        value = F(max(selected) - min(selected))
    return (), (), value, "matches" if value == claimed else "differs"


def indexed(rows, roster, version, kind, claimed):
    validate(rows, roster, version, kind, claimed)
    table = {}
    for k, v, x in rows:
        table.setdefault((v, k), set()).add(x)
    keys = [(version, k) for k in roster]
    missing = tuple(k for v, k in keys if (v, k) not in table)
    conflicts = tuple(k for v, k in keys if len(table.get((v, k), ())) > 1)
    if missing or conflicts:
        return missing, conflicts, None, "unresolved"
    values = sorted(next(iter(table[key])) for key in keys)
    val = (F(values[-1]) - F(values[0]) if kind == "spread"
           else sum((F(x, len(values) if kind == "mean" else 1) for x in values), F(0)))
    return (), (), val, ("matches", "differs")[val != claimed]


def main():
    name = ("a", "b", "c")
    base = (("a", "r1", 1), ("b", "r1", 3), ("a", "r2", 9))
    examples = (
        (base, ("a", "b"), "r1", "mean", F(2), ((), (), F(2), "matches")),
        (base, ("a", "b"), "r1", "spread", F(1), ((), (), F(2), "differs")),
        (base, ("a", "b"), "r2", "sum", F(9), (("b",), (), None, "unresolved")),
        (base + (("a", "r1", 0),), name, "r1", "sum", F(4),
         (("c",), ("a",), None, "unresolved")),
        (base + (base[0],), ("a",), "r1", "spread", F(0), ((), (), F(0), "matches")),
    )
    for *args, expected in examples:
        require(scanning(*args) == indexed(*args) == expected, "worked")
    count = 0
    for modes in product(((), (0,), (3,), (0, 3)), repeat=6):
        rows = tuple((k, v, x) for (k, v), vals in zip(product(name, ("r1", "r2")), modes)
                     for x in vals)
        for mask in product((0, 1), repeat=3):
            out = tuple(k for k, yes in zip(name, mask) if yes)
            if not out:
                continue
            for v, kind in product(("r1", "r2"), ("mean", "sum", "spread")):
                args = out, v, kind, F(3)
                got = scanning(rows, *args)
                require(got == indexed(rows, *args), "finite")
                require(got == indexed(rows[::-1] + rows, *args), "duplicates and order")
                count += 1
    for method in (scanning, indexed):
        for args in ((base, ("a", "a"), "r1", "sum", F(0)),
                     (base, name, "", "sum", F(0)),
                     (base, name, "r1", "unknown", F(0))):
            try:
                method(*args)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(examples)} finite_cases={count} negatives=6 exact=1")


if __name__ == "__main__":
    main()
