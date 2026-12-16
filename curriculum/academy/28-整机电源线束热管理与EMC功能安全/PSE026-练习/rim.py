"""Fictional circular reading-card word matching. No device or external data."""
from itertools import product
import json


def modulo(ring, word):
    n = len(ring)
    if len(word) > n:
        return []
    if n == 0:
        return [0] if not word else []
    return [i for i in range(n) if all(ring[(i+j) % n] == x
                                     for j, x in enumerate(word))]


def doubled(ring, word):
    n = len(ring)
    if len(word) > n:
        return []
    if n == 0:
        return [0] if not word else []
    book = ring+ring
    return [i for i in range(n) if book[i:i+len(word)] == word]


def main():
    cases = (
        ("wrap", "ABCD", "DA", [3]),
        ("plain", "ABCD", "BC", [1]),
        ("periodic", "ABAB", "BA", [1, 3]),
        ("direction", "ABCD", "AD", []),
        ("overlong", "AB", "ABA", []),
        ("empty_word", "AB", "", [0, 1]),
        ("empty_ring", "", "", [0]),
    )
    out = {}
    for name, ring, word, expected in cases:
        if modulo(ring, word) != expected or doubled(ring, word) != expected:
            raise RuntimeError(name)
        out[name] = expected
    count = 0
    for n in range(5):
        for a in product("AB", repeat=n):
            ring = "".join(a)
            for m in range(n+2):
                for b in product("AB", repeat=m):
                    word = "".join(b)
                    if modulo(ring, word) != doubled(ring, word):
                        raise RuntimeError((ring,word))
                    count += 1
    print(json.dumps({"cases":out,"finite_crosscheck":count},sort_keys=True))


if __name__ == "__main__":
    main()
