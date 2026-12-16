from itertools import product
from math import prod


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(domains, query, roster):
    require(len(domains) == len(query) == 3, "coordinates")
    require(all(d and q and q <= d for d, q in zip(domains, query)), "domain")
    require(all(len(row) == 3 and all(v in d for v, d in zip(row, domains))
                for row in roster), "row")


def enumerate_worlds(domains, query, roster):
    validate(domains, query, roster)
    yes, no = [], []
    for row in product(*(sorted(q) for q in query)):
        (yes if row in roster else no).append(row)
    kind = "mixed" if yes and no else ("agrees" if yes else "denied")
    return kind, len(yes), len(no), yes[0] if yes else None, no[0] if no else None


def set_intersection(domains, query, roster):
    validate(domains, query, roster)
    yes = {row for row in roster if all(v in q for v, q in zip(row, query))}
    total = prod(map(len, query))
    denied = total - len(yes)
    no_example = None
    if denied:
        prefix = ()
        for level, choices in enumerate(query):
            capacity = prod(len(q) for q in query[level+1:])
            for v in sorted(choices):
                p = prefix + (v,)
                if sum(row[:len(p)] == p for row in yes) < capacity:
                    prefix = p
                    break
        no_example = prefix
    kind = "denied" if not yes else ("agrees" if not denied else "mixed")
    return kind, len(yes), denied, min(yes) if yes else None, no_example


def main():
    domain = (frozenset((0, 1)),)*3
    examples = (
        (domain, {(0, 0, 0)}, ("mixed", 1, 7, (0, 0, 0), (0, 0, 1))),
        (({0}, {0}, {0}), {(0, 0, 0)}, ("agrees", 1, 0, (0, 0, 0), None)),
        (({0}, {1}, {0}), {(0, 0, 0)}, ("denied", 0, 1, None, (0, 1, 0))),
        (domain, set(product((0, 1), repeat=3)),
         ("agrees", 8, 0, (0, 0, 0), None)),
        (({1}, {0, 1}, {0, 1}), {(1, 0, 0), (1, 0, 1)},
         ("mixed", 2, 2, (1, 0, 0), (1, 1, 0))),
    )
    for query, roster, result in examples:
        require(enumerate_worlds(domain, query, roster)
                == set_intersection(domain, query, roster) == result, "worked")
    rows = tuple(product((0, 1), repeat=3))
    count = 0
    for bits in product((0, 1), repeat=len(rows)):
        roster = {r for r, bit in zip(rows, bits) if bit}
        for query in product(({0}, {1}, {0, 1}), repeat=3):
            require(enumerate_worlds(domain, query, roster)
                    == set_intersection(domain, query, roster), "finite audit")
            count += 1
    for method in (enumerate_worlds, set_intersection):
        for query, roster in (((set(), {0}, {0}), set()),
                              (({0}, {2}, {0}), set()),
                              (({0}, {1}, {0}), {(0, 1, 7)})):
            try:
                method(domain, query, roster)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(examples)} finite_cases={count} negatives=6 exact=1")


if __name__ == "__main__":
    main()
