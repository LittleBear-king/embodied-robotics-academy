from collections import Counter
from itertools import product

KEYS = {"A": "blue", "B": "gold"}
TOKENS = ("A", "B", "", "?")

def stream(tokens):
    seen = set()
    output = []
    for key in tokens:
        if not key:
            output.append("missing")
        elif key not in KEYS:
            output.append("unknown")
        elif key in seen:
            output.append("duplicate")
        else:
            output.append(KEYS[key])
            seen.add(key)
    return tuple(output)

def matrix(tokens):
    out = {i: "missing" if key == "" else "unknown" for i, key in enumerate(tokens)}
    for key, target in KEYS.items():
        rows = [i for i, value in enumerate(tokens) if value == key]
        if rows:
            out[min(rows)] = target
            for i in rows:
                if i != min(rows):
                    out[i] = "duplicate"
    return tuple(out[i] for i in range(len(tokens)))

def audit(tokens, outcomes):
    if len(tokens) != len(outcomes):
        raise ValueError("ledger cardinality")
    for key, target in KEYS.items():
        matching = [i for i, value in enumerate(tokens) if value == key]
        accepted = [i for i, label in enumerate(outcomes) if label == target]
        if accepted != matching[:1]:
            raise ValueError("wrong first occurrence")
    for i, (key, label) in enumerate(zip(tokens, outcomes)):
        if label == "duplicate":
            if key not in KEYS or key not in tokens[:i]:
                raise ValueError("wrong duplicate provenance")
        elif key not in KEYS and label != ("missing" if key == "" else "unknown"):
            raise ValueError("wrong quarantine provenance")
        elif key in KEYS and label not in ("duplicate", KEYS[key]):
            raise ValueError("wrong known disposition")
    return tuple(sorted(Counter(outcomes).items()))

def main():
    n = 0
    for width in range(7):
        for tokens in product(TOKENS, repeat=width):
            a, b = stream(tokens), matrix(tokens)
            if a != b or audit(tokens, a) != audit(tokens, b):
                raise RuntimeError("different ledger")
            n += 1
    cases = [
        ((), ()), (("A",), ("blue",)), (("B",), ("gold",)),
        (("?", ""), ("unknown","missing")),
        (("A","B","A","B"), ("blue","gold","duplicate","duplicate")),
        (("","A","?","A"), ("missing","blue","unknown","duplicate")),
    ]
    for tokens, expected in cases:
        if stream(tokens) != expected or matrix(tokens) != expected:
            raise RuntimeError("named case")
    for tokens, mutant in [
        (("A","A"), ("duplicate","blue")),
        (("A","B"), ("gold","blue")),
        (("?",), ("missing",)),
        (("A",), ()),
        (("B",), ("duplicate",)),
    ]:
        try:
            audit(tokens, mutant)
        except ValueError:
            continue
        raise RuntimeError("mutant survived")
    print(f"ledgers={n} named={len(cases)} mutants=5")

if __name__ == "__main__":
    main()
