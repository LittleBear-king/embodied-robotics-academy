import json
from fractions import Fraction as F

# Values are expressed in integer grid indices (value * 4), not floats.
CASES = (
    ("exact", 2, 4, 1, 3, 3),
    ("keep_positive", 2, 3, 0, 2, 2),
    ("change_positive", 2, 3, -1, 1, 0),
    ("change_negative", -2, 3, 1, -1, 0),
    ("adjacent_non_tie", 1, 3, -1, 0, 0),
    ("even_translation", 2, 3, 2, 4, 4),
    ("other_tie_direction", 2, 1, 1, 1, 2),
)


def even_index(numerator):
    q, r = divmod(numerator, 4)
    return q + int(r > 2 or (r == 2 and q % 2 == 1))


def paths(a, b, c):
    return even_index(a * b) + c, even_index(a * b + 4 * c)


def independent(a, b, c):
    a, b, c = (F(x, 4) for x in (a, b, c))
    return round(a * b * 4) + int(c * 4), round((a * b + c) * 4)


def require(test, tag):
    if not test:
        raise RuntimeError(tag)


def main():
    rows = []
    for tag, a, b, c, split, fused in CASES:
        actual = paths(a, b, c)
        require(actual == (split, fused) == independent(a, b, c), tag)
        rows.append([tag, *actual])
    discordant = 0
    tested = 0
    for a in range(-6, 7):
        for b in range(-6, 7):
            for c in range(-4, 5):
                split, fused = paths(a, b, c)
                require((split, fused) == independent(a, b, c), "independent arithmetic")
                expect_gap = a * b % 4 == 2 and c % 2 != 0
                require(abs(split - fused) == int(expect_gap), "theorem")
                require(paths(-a, b, -c) == (-split, -fused), "sign symmetry")
                discordant += split != fused
                tested += 1
    require(paths(2, 3, 0)[0] == paths(2, 3, 0)[1], "weak witness")
    require(paths(2, 3, -1)[0] != paths(2, 3, -1)[1], "not bit equivalent")
    require((paths(2, 3, -1)[0] > 0) != (paths(2, 3, -1)[1] > 0), "label change")
    require(round(F(2, 4)) != 1, "tie-away mutant")
    print(json.dumps({"rows": rows, "tested": tested, "discordant": discordant},
                     sort_keys=True))


if __name__ == "__main__":
    main()
