from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(keys, universe, records):
    require(bool(universe) and len(universe) == len(set(universe)), "colors")
    require(len(keys) == len(set(keys)), "duplicate claim")
    for key in tuple(keys) + tuple(k for _, k, _ in records):
        require(len(key) == 3 and all(type(x) is str and x for x in key), "scope key")
    ids = [rid for rid, _, _ in records]
    require(len(ids) == len(set(ids)) and all(type(rid) is str and rid for rid in ids),
            "source identity")
    require(all(bool(color) and color <= set(universe) for _, _, color in records),
            "source values")


def enumerate_colors(keys, universe, records):
    validate(keys, universe, records)
    outcomes = []
    for key in keys:
        source_ids = tuple(sorted(rid for rid, k, _ in records if k == key))
        if not source_ids:
            outcomes.append((key, "uncovered", (), ()))
            continue
        allowed = tuple(c for c in universe
                        if all(c in values for _, k, values in records if k == key))
        state = "contradiction" if not allowed else ("covered" if len(allowed) == 1 else "partial")
        outcomes.append((key, state, allowed, source_ids))
    extras = tuple(sorted(rid for rid, k, _ in records if k not in keys))
    return tuple(outcomes), extras


def reduction(keys, universe, records):
    validate(keys, universe, records)
    grouped = {}
    extras = []
    for rid, k, values in records:
        if k not in keys:
            extras.append(rid)
            continue
        allowed, receipts = grouped.setdefault(k, (set(universe), []))
        allowed.intersection_update(values)
        receipts.append(rid)
    result = []
    for k in keys:
        if k not in grouped:
            result.append((k, "uncovered", (), ()))
            continue
        allowed, ids = grouped[k]
        state = ("contradiction", "covered", "partial")[min(2, len(allowed))]
        result.append((k, state, tuple(c for c in universe if c in allowed),
                       tuple(sorted(ids))))
    return tuple(result), tuple(sorted(extras))


def main():
    keys = (
        ("p", "a", "r1"), ("q", "a", "r1"), ("p", "a", "r2"),
    )
    p, q, rev = keys
    colors = ("red", "blue", "white")
    cases = (
        ((("s1", p, {"red"}),), (p,), (((p, "covered", ("red",), ("s1",)),), ())),
        ((("s1", p, {"red"}),), (q,), (((q, "uncovered", (), ()),), ("s1",))),
        ((("s1", p, {"red"}),), (rev,), (((rev, "uncovered", (), ()),), ("s1",))),
        ((("s1", p, {"red", "blue"}),), (p,),
         (((p, "partial", ("red", "blue"), ("s1",)),), ())),
        ((("s1", p, {"red"}), ("s2", p, {"blue"})), (p,),
         (((p, "contradiction", (), ("s1", "s2")),), ())),
    )
    for records, claims, want in cases:
        require(enumerate_colors(claims, colors, records)
                == reduction(claims, colors, records) == want, "worked")
    choices = [frozenset(c for c, b in zip(colors, bits) if b)
               for bits in product((0, 1), repeat=3)]
    total = 0
    for options in product(choices, repeat=4):
        rs = tuple((str(i), k, vals) for i, (k, vals)
                   in enumerate(zip((p, p, q, rev), options)) if vals)
        for mask in product((0, 1), repeat=3):
            ks = tuple(k for k, keep in zip(keys, mask) if keep)
            require(enumerate_colors(ks, colors, rs) == reduction(ks, colors, rs[::-1]),
                    "finite audit")
            total += 1
    for method in (enumerate_colors, reduction):
        for query, rs in (((p, p), ()), ((p,), (("x", p, {"wrong"}),)),
                          ((p,), (("s", p, {"red"}), ("s", q, {"blue"})))):
            try:
                method(query, colors, rs)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(cases)} finite_cases={total} negatives=6 exact=1")


if __name__ == "__main__":
    main()
