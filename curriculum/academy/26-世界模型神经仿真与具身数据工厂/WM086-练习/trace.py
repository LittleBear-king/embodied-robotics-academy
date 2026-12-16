"""A finite classroom ledger of invented labels. No training or I/O."""
from collections import Counter
from itertools import product
from fractions import Fraction

SPLITS = ("train", "validation", "test")
CLASSES = (0, 1)
EPOCHS = (1, 2, 3)
IDENTITY = ("paper-generator-v1", 17, "split-v1", "model-rule-v1",
            "earliest-validation-accuracy-v1")
CARDS = {f"{split}-{i}": (split, i % 2) for split in SPLITS for i in range(2)}
KEYS = {(e, card) for e in EPOCHS for card in CARDS}


def require(predicate, message):
    if not predicate:
        raise ValueError(message)


def index(identity, rows):
    require(identity == IDENTITY, "identity mismatch")
    result = {}
    for epoch, card, label in rows:
        key = (epoch, card)
        require(type(epoch) is int and key in KEYS, "unknown prediction key")
        require(key not in result, "duplicate prediction key")
        require(type(label) is int and label in CLASSES, "unknown class")
        result[key] = label
    require(result.keys() == KEYS, "incomplete prediction grid")
    return result


def by_histogram(identity, rows):
    guesses = index(identity, rows)
    counts = Counter((epoch, *CARDS[card], guess)
                     for (epoch, card), guess in guesses.items())
    matrices = {
        (e, s): tuple(tuple(counts[e, s, y, g] for g in CLASSES) for y in CLASSES)
        for e in EPOCHS for s in SPLITS
    }

    def metric(e, s):
        m = matrices[e, s]
        return Fraction(m[0][0] + m[1][1], sum(sum(row) for row in m))

    chosen = max(EPOCHS, key=lambda epoch: (metric(epoch, "validation"), -epoch))
    return matrices, chosen, metric(chosen, "test")


def by_filters(identity, rows):
    require(identity == IDENTITY, "identity mismatch")
    seen = [(e, c) for e, c, _ in rows]
    require(all(type(e) is int and (e, c) in KEYS for e, c in seen),
            "unknown prediction key")
    require(len(set(seen)) == len(seen), "duplicate prediction key")
    require(all(type(g) is int and g in CLASSES for _, _, g in rows),
            "unknown class")
    require(set(seen) == KEYS, "incomplete prediction grid")
    matrices = {}
    val = {}
    test = {}
    for epoch in EPOCHS:
        for split in SPLITS:
            subset = [(CARDS[c][1], g) for e, c, g in rows
                      if e == epoch and CARDS[c][0] == split]
            matrices[epoch, split] = tuple(
                tuple(len([1 for a, b in subset if a == y and b == g])
                      for g in CLASSES) for y in CLASSES
            )
            if split in ("validation", "test"):
                scores = val if split == "validation" else test
                scores[epoch] = Fraction(sum(a == b for a, b in subset), len(subset))
    best = max(val.values())
    chosen = next(epoch for epoch in EPOCHS if val[epoch] == best)
    return matrices, chosen, test[chosen]


def reject(identity, rows, expected):
    for func in (by_histogram, by_filters):
        try:
            func(identity, rows)
        except ValueError as exc:
            require(str(exc) == expected, "wrong diagnostic")
        else:
            raise RuntimeError("malformed ledger accepted")


def main():
    keys = sorted(KEYS)
    perfect = [(e, c, CARDS[c][1]) for e, c in keys]
    example = [(e, c, 1 - g if c == "test-1" and e == 1 else g)
               for e, c, g in perfect]
    result = by_histogram(IDENTITY, example)
    require(result == by_filters(IDENTITY, example[::-1]), "order dependence")
    require(result[1:] == (1, Fraction(1, 2)), "selection consulted test")
    require(result[0][1, "test"] == ((1, 0), (1, 0)), "wrong orientation")
    require(result[0][2, "test"] == ((1, 0), (0, 1)), "wrong perfect matrix")
    reject(IDENTITY, perfect[:-1], "incomplete prediction grid")
    reject(IDENTITY, perfect + perfect[:1], "duplicate prediction key")
    reject(IDENTITY, perfect[:-1] + [(3, "other", 0)], "unknown prediction key")
    reject(IDENTITY, perfect[:-1] + [(*keys[-1], 2)], "unknown class")
    reject((*IDENTITY[:1], 18, *IDENTITY[2:]), perfect, "identity mismatch")
    reject(IDENTITY, perfect[:-1] + [(True, keys[-1][1], 0)], "unknown prediction key")
    # Fix the training rows and vary validation and test labels exhaustively.
    variable = [(e, c) for e, c in keys if CARDS[c][0] != "train"]
    fixed = [(e, c, CARDS[c][1]) for e, c in keys if CARDS[c][0] == "train"]
    count = 0
    for bits in product(CLASSES, repeat=len(variable)):
        rows = fixed + [(*k, b) for k, b in zip(variable, bits)]
        a = by_histogram(IDENTITY, rows)
        b = by_filters(IDENTITY, rows[::-1])
        require(a == b, "dual computation differs")
        count += 1
    print("finite_cases", count)
    print("negative_controls", 6)
    print("selected_epoch", result[1])
    print("selected_test_accuracy", result[2])


if __name__ == "__main__":
    main()
