"""Paper logical cards only. No equipment, effects, actual failure statistics or qualification."""
from itertools import combinations, product

NAMES = ("loss", "path", "margin", "insulation", "rotor", "load")
# Synthetic Boolean structure; no claim it represents any real device.
TREE = ("OR", ("AND", "loss", "path"), ("AND", "loss", "margin"),
        "insulation", ("AND", "rotor", "load"))


def evaluate(tree, flags):
    if isinstance(tree, str):
        return flags[tree]
    op, *children = tree
    return (all if op == "AND" else any)(evaluate(node, flags) for node in children)


def cut_sets():
    found = []
    for n in range(len(NAMES) + 1):
        for names in combinations(NAMES, n):
            s = frozenset(names)
            if evaluate(TREE, {v: v in s for v in NAMES}):
                if not any(previous <= s for previous in found):
                    found.append(s)
    return found


def bounds(known):
    missing = [v for v in NAMES if known.get(v) is None]
    possible = {
        evaluate(TREE, {v: known[v] for v in NAMES if known.get(v) is not None}
                 | dict(zip(missing, values, strict=True)))
        for values in product((False, True), repeat=len(missing))
    }
    return min(possible), max(possible)


def verify():
    expected = {frozenset(s) for s in (("loss", "path"), ("loss", "margin"), ("insulation",), ("rotor", "load"))}
    assert set(cut_sets()) == expected
    for v in product((False, True), repeat=len(NAMES)):
        a, b, c, d, e, f = v
        independent = any(s <= {name for name, flag in zip(NAMES, v, strict=True) if flag} for s in expected)
        assert evaluate(TREE, dict(zip(NAMES, v, strict=True))) == independent
        assert independent == bool((a and (b or c)) or d or (e and f))
    assert bounds({"loss": True, "path": None, "margin": False, "insulation": False, "rotor": False}) == (False, True)
    assert bounds({"loss": False, "insulation": False, "load": False}) == (False, False)
    assert bounds({"insulation": True}) == (True, True)
    print("PASS: all 64 states, 4 paper cut sets, definite yes/no and incomplete observation")
    print("Logical consequences in invented model only. No actual device inference or test approval.")


if __name__ == "__main__":
    verify()
