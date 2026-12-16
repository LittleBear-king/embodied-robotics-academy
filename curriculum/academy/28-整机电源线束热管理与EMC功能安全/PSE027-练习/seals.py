"""Public fictional five-cell seal exercise, not real compatibility evidence."""
from itertools import product
import json

CODE = ("00000", "11100", "10011", "01111")
COLUMNS = ((1,0,0),(1,1,0),(0,1,0),(1,0,1),(0,0,1))


def nearest(value):
    matches = [c for c in CODE if sum(a != b for a,b in zip(c,value)) <= 1]
    if len(matches) > 1:
        raise RuntimeError("codebook distance incorrect")
    return matches[0] if matches else None


def syndrome(value):
    bits = list(map(int,value))
    checks = (bits[0] ^ bits[1] ^ bits[3], bits[1] ^ bits[2], bits[3] ^ bits[4])
    if checks == (0,0,0):
        return value
    if checks not in COLUMNS:
        return None
    bits[COLUMNS.index(checks)] ^= 1
    return "".join(map(str,bits))


def main():
    examples = (
        ("valid", "10011", "10011"),
        ("one_flip", "10000", "00000"),
        ("outside_radius", "00101", None),
        ("two_flip_alias", "11000", "11100"),
        ("two_flip_alias_alt", "10001", "10011"),
    )
    out = {}
    for name, value, expected in examples:
        if nearest(value) != expected or syndrome(value) != expected:
            raise RuntimeError(name)
        out[name] = expected
    for bits in product("01", repeat=5):
        value = "".join(bits)
        if nearest(value) != syndrome(value):
            raise RuntimeError(value)
    distances = [sum(a != b for a,b in zip(p,q))
                 for i,p in enumerate(CODE) for q in CODE[i+1:]]
    if min(distances) != 3:
        raise RuntimeError("minimum distance")
    print(json.dumps({"cases":out,"all_observations":32,"min_distance":3},sort_keys=True))


if __name__=="__main__":
    main()
