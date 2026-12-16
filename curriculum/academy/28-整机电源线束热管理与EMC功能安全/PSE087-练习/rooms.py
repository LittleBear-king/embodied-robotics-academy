from itertools import product
from math import prod


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(domains, rules):
    n = len(domains)
    require(all(type(d) is int and d > 0 for d in domains), "domain")
    for scope, rows in rules:
        require(len(set(scope)) == len(scope)
                and all(type(i) is int and 0 <= i < n for i in scope), "scope")
        require(all(len(row) == len(scope)
                    and all(type(v) is int and 0 <= v < domains[i]
                            for i, v in zip(scope, row))
                    for row in rows), "row")


def enumeration(domains, rules):
    validate(domains, rules)
    return sum(all(tuple(state[i] for i in scope) in rows for scope, rows in rules)
               for state in product(*(range(d) for d in domains)))


def elimination(domains, rules):
    validate(domains, rules)
    factors = [(scope, {r: 1 for r in rows}) for scope, rows in rules]
    for variable, width in enumerate(domains):
        active = [(s, t) for s, t in factors if variable in s]
        factors = [(s, t) for s, t in factors if variable not in s]
        if not active:
            factors.append(((), {(): width}))
            continue
        scope = tuple(sorted(set().union(*(set(s) for s, _ in active))
                             - {variable}))
        summary = {}
        for row in product(*(range(domains[i]) for i in scope)):
            assigned = dict(zip(scope, row))
            count = 0
            for v in range(width):
                assigned[variable] = v
                count += prod(t.get(tuple(assigned[i] for i in s), 0)
                              for s, t in active)
            if count:
                summary[row] = count
        factors.append((scope, summary))
    return prod(table.get((), 0) for _, table in factors)


def main():
    same = {(0, 0), (1, 1)}
    diff = {(0, 1), (1, 0)}
    scopes = ((0, 1), (1, 2), (2, 0))
    examples = (
        ((2, 2, 2), list(zip(scopes, (diff, diff, diff))), 0),
        ((2, 2, 2), list(zip(scopes, (same, diff, diff))), 2),
        ((2, 3), [((0,), {(1,)})], 3),
        ((2,), [((), set())], 0),
        ((), [((), {()})], 1),
    )
    for d, r, want in examples:
        require(enumeration(d, r) == elimination(d, r) == want, "worked")
    rows = tuple(product(range(2), repeat=2))
    tables = [{r for bit, r in zip(mask, rows) if bit}
              for mask in product(range(2), repeat=4)]
    total = 0
    for rs in product(tables, repeat=3):
        rules = list(zip(scopes, rs))
        require(enumeration((2, 2, 2), rules) == elimination((2, 2, 2), rules),
                "finite check")
        total += 1
    for method in (enumeration, elimination):
        for d, r in (((0,), []), ((2,), [((0, 0), {(0, 0)})]),
                     ((2,), [((0,), {(2,)})])):
            try:
                method(d, r)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(examples)} finite_cases={total} negatives=6 exact=1")


if __name__ == "__main__":
    main()
