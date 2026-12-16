"""Entirely fictional paper-strip window audit; no external inputs."""
from itertools import product


def require(ok, why):
    if not ok:
        raise ValueError(why)


def validate(cards, width):
    require(1 <= width <= len(cards), "window")
    require(all(c in ("Y", "N", "?") for c in cards), "code")


def partial(cards, width):
    validate(cards, width)
    sums = [(0, 0)]
    for card in cards:
        lo, hi = sums[-1]
        sums.append((lo + (card == "Y"), hi + (card != "N")))
    pair = [(sums[i+width][0] - sums[i][0], sums[i+width][1] - sums[i][1])
            for i in range(len(cards) - width + 1)]
    low = min(a for a, _ in pair)
    high = min(b for _, b in pair)
    return low, high


def all_completions(cards, width):
    validate(cards, width)
    results = []
    for replacements in product((0, 1), repeat=cards.count("?")):
        replacement = iter(replacements)
        full = [next(replacement) if c == "?" else int(c == "Y") for c in cards]
        results.append(min(sum(full[i:i+width]) for i in range(len(full)-width+1)))
    return min(results), max(results)


def test():
    tested = 0
    for n in range(1, 7):
        for cards in product("YN?", repeat=n):
            cards = "".join(cards)
            for w in range(1, n+1):
                require(partial(cards, w) == all_completions(cards, w), "window-bounds")
                tested += 1
    require(partial("YNYNYN", 3) == (1, 1), "separated")
    require(partial("YYYNNN", 3) == (0, 0), "clustered")
    require(partial("Y??NY", 3) == (0, 2), "missing-example")
    for cards, w, reason in (("YN", 0, "window"), ("Y?", 3, "window"), ("YX", 2, "code")):
        for f in (partial, all_completions):
            try:
                f(cards, w)
            except ValueError as exc:
                require(str(exc) == reason, "wrong-reason")
            else:
                raise RuntimeError("inadmissible strip")
    print(f"fictional window checks: {tested}; worked contrasts: 3; negative cases: 3")


if __name__ == "__main__":
    test()
