"""Integer decompositions of an invented three-toggle catalogue table."""

from itertools import product

MASKS = tuple(range(8))
EXPECTED = (20, 3, 2, 4, -1, -2, 0, 2)
SAMPLE = (20, 23, 22, 29, 19, 20, 21, 28)


def check(condition, evidence):
    if not condition:
        raise RuntimeError(evidence)


def validate(values):
    if len(values) != 8 or any(type(v) is not int for v in values):
        raise ValueError("all eight integer cells required")


def strict_subtraction(values):
    validate(values)
    result = {}
    for target in sorted(MASKS, key=lambda m: bin(m).count("1")):
        previous = sum(c for mask, c in result.items() if mask & target == mask)
        result[target] = values[target] - previous
    return tuple(result[m] for m in MASKS)


def from_parity(values):
    validate(values)
    result = []
    for target in MASKS:
        total = 0
        part = target
        while True:
            sign = (-1) ** bin(target ^ part).count("1")
            total += sign * values[part]
            if part == 0:
                break
            part = (part - 1) & target
        result.append(total)
    return tuple(result)


def construct(coefficients):
    return tuple(
        sum(coefficients[m] for m in MASKS if m & target == m)
        for target in MASKS
    )


def review(values):
    coeff = strict_subtraction(values)
    check(coeff == from_parity(values), ("coefficients", values))
    check(construct(coeff) == values, ("reconstruction", values, coeff))
    return coeff


def main():
    fixed = review(SAMPLE)
    check(fixed == EXPECTED, "manual table")
    print("coefficients by mask: " + " ".join(map(str, fixed)))
    check(construct(fixed)[7] == 28 and sum(fixed[1:]) == 8, "manual all-on delta")
    print("all-on reconstructed=28; all-on delta=8")
    shifted = tuple(v + 5 for v in SAMPLE)
    check(review(shifted) == (25,) + EXPECTED[1:], "constant shift")
    changed = tuple(v + (1 if m == 3 else 0) for m, v in enumerate(SAMPLE))
    change_delta = tuple(b - a for a, b in zip(fixed, review(changed)))
    check(change_delta == (0, 0, 0, 1, 0, 0, 0, -1), "single cell mutation")
    print("global shift and single-cell mutation verified")
    invalid = 0
    for candidate in (SAMPLE[:-1], SAMPLE + (0,), SAMPLE[:-1] + (False,)):
        try:
            review(candidate)
        except ValueError:
            invalid += 1
        else:
            raise RuntimeError("invalid full table was accepted")
    tables = 0
    for fixture in product((-1, 0, 1), repeat=8):
        review(fixture)
        tables += 1
    check((tables, invalid) == (6561, 3), "wrong offline coverage")
    print(f"tables={tables}; reconstructed cells={tables * 8}; bad tables rejected={invalid}")


if __name__ == "__main__":
    main()
