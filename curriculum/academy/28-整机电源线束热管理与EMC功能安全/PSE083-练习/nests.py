from functools import lru_cache
from itertools import product
from math import comb


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(word):
    require(all(ch in "()" for ch in word), "alphabet")


def prefix(word):
    validate(word)
    bal = 0
    for ch in word:
        bal += 1 if ch == "(" else -1
        if bal < 0:
            return False
    return bal == 0


@lru_cache(maxsize=None)
def decomposition(word):
    validate(word)
    if not word:
        return True
    if len(word) % 2 or word[0] != "(":
        return False
    return any(word[j] == ")" and decomposition(word[1:j])
               and decomposition(word[j + 1:]) for j in range(1, len(word), 2))


def main():
    examples = {"": True, "()()": True, "(())": True, ")(": False, "(()": False}
    for w, expected in examples.items():
        require(prefix(w) == decomposition(w) == expected, "worked")
    count = 0
    for n in range(13):
        valid = 0
        for letters in product("()", repeat=n):
            w = "".join(letters)
            require(prefix(w) == decomposition(w), "finite audit")
            valid += prefix(w)
            count += 1
        target = 0 if n % 2 else comb(n, n // 2) // (n // 2 + 1)
        require(valid == target, "Catalan count")
    for method in (prefix, decomposition):
        for invalid in ("a", " )", "(x)"):
            try:
                method(invalid)
            except ValueError:
                pass
            else:
                raise RuntimeError("unknown symbol accepted")
    print(f"worked={len(examples)} finite_cases={count} negatives=6 exact=1")


if __name__ == "__main__":
    main()
