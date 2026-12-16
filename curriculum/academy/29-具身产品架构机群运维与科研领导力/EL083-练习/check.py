def by_stamp(stale, faded):
    return stale

def by_ink(stale, faded):
    return faded

def interaction(stale, faded):
    return stale and faded

IDEAS = {"stamp": by_stamp, "ink": by_ink, "both": interaction}

def compatible(rows):
    return tuple(name for name, rule in IDEAS.items()
                 if all(out is None or rule(stale, faded) == out
                        for stale, faded, out in rows))

base = [(False, False, False), (True, True, True)]
cases = [
    (base, ("stamp", "ink", "both")),
    (base + [(True, False, True)], ("stamp",)),
    (base + [(False, True, True)], ("ink",)),
    (base + [(True, False, False)], ("ink", "both")),
    (base + [(True, False, False), (False, True, False)], ("both",)),
    (base + [(True, False, None)], ("stamp", "ink", "both")),
    (base + [(True, False, True), (False, True, True)], ()),
    (base + [(True, False, True), (True, False, False)], ()),
]
for i, (rows, expected) in enumerate(cases, 1):
    actual = compatible(rows)
    if actual != expected:
        raise RuntimeError((i, actual, expected))
    print(i, actual)
