from itertools import combinations, permutations, product

CARDS = ("review", "withdraw", "print", "note")


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def clean(vertices, pairs):
    if len(vertices) != len(set(vertices)) or not {"withdraw", "print"}.issubset(vertices):
        raise ValueError("invalid vertices")
    for a, b in pairs:
        if a not in vertices or b not in vertices or a == b:
            raise ValueError("invalid edge")
    return set(pairs)


def exhaustive(vertices, pairs):
    pairs = clean(vertices, pairs)
    seen = set()
    for order in permutations(vertices):
        positions = {card: i for i, card in enumerate(order)}
        if all(positions[a] < positions[b] for a, b in pairs):
            seen.add(positions["withdraw"] < positions["print"])
    return {frozenset(): "conflict", frozenset({True}): "earlier",
            frozenset({False}): "later", frozenset({True, False}): "either"}[frozenset(seen)]


def closure(vertices, pairs):
    reached = clean(vertices, pairs)
    for v in vertices:
        for a in vertices:
            for b in vertices:
                if (a, v) in reached and (v, b) in reached:
                    reached.add((a, b))
    if any((v, v) in reached for v in vertices):
        return "conflict"
    if ("withdraw", "print") in reached:
        return "earlier"
    if ("print", "withdraw") in reached:
        return "later"
    return "either"


def main():
    sample = [
        ({("review", "withdraw"), ("review", "print")}, "either"),
        ({("withdraw", "note"), ("note", "print")}, "earlier"),
        ({("print", "review"), ("review", "withdraw")}, "later"),
        ({("withdraw", "review"), ("review", "print"), ("print", "withdraw")}, "conflict"),
    ]
    for pairs, label in sample:
        require(exhaustive(CARDS, pairs) == closure(CARDS, pairs) == label, label)
    unordered_pairs = tuple(combinations(CARDS, 2))
    counts = {k: 0 for _, k in sample}
    for picks in product(range(4), repeat=len(unordered_pairs)):
        edges = set()
        for mask, (a, b) in zip(picks, unordered_pairs):
            if mask & 1:
                edges.add((a, b))
            if mask & 2:
                edges.add((b, a))
        answer = closure(CARDS, edges)
        require(answer == exhaustive(CARDS, edges), "finite counterexample")
        counts[answer] += 1
    require(sum(counts.values()) == 4096, "denominator")
    for invalid in [tuple(CARDS) + ("print",), ("withdraw", "note")]:
        for algorithm in (closure, exhaustive):
            try:
                algorithm(invalid, set())
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid roster accepted")
    for invalid in [{("withdraw", "withdraw")}, {("note", "unknown")}]:
        for algorithm in (closure, exhaustive):
            try:
                algorithm(CARDS, invalid)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid edge accepted")
    print("PSE052 fictional orders", " ".join(f"{k}={v}" for k, v in counts.items()))
    print("worked=4 malformed=4 graphs=4096")


if __name__ == "__main__":
    main()
