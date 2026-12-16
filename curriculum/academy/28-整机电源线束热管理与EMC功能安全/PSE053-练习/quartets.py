from itertools import product

BASES = (2, 3, 4)


def check(row):
    if len(row) != len(BASES) or any(
        type(v) is not int or not 0 <= v < b for v, b in zip(row, BASES)
    ):
        raise ValueError("out of the fictional box")


def order(a, b):
    check(a)
    check(b)
    for left, right in zip(a, b):
        if left < right:
            return -1
        if left > right:
            return 1
    return 0


def code(row):
    check(row)
    rank = 0
    for digit, base in zip(row, BASES):
        rank = rank * base + digit
    return rank


def numeric(a, b):
    ra, rb = code(a), code(b)
    return (ra > rb) - (ra < rb)


def decode(rank):
    if type(rank) is not int or not 0 <= rank < 24:
        raise ValueError("invalid paper rank")
    digits = []
    for base in reversed(BASES):
        rank, digit = divmod(rank, base)
        digits.append(digit)
    return tuple(reversed(digits))


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def main():
    cards = tuple(product(*(range(b) for b in BASES)))
    require(tuple(map(code, cards)) == tuple(range(24)), "all ranks")
    for a in cards:
        require(decode(code(a)) == a, "round trip")
        for b in cards:
            require(order(a, b) == numeric(a, b) == -order(b, a), "comparison")
            for c in cards:
                if order(a, b) <= 0 and order(b, c) <= 0:
                    require(order(a, c) <= 0, "transitivity")
    a, b = (1, 0, 0), (0, 2, 3)
    require(order(a, b) == 1 and sum(a) < sum(b), "sum counterexample")
    require(code(a) - code(b) == 1, "adjacent groups")
    require(order((0, 0, 1), (0, 1, 0)) == -1, "middle field")
    require(order((1, 2, 1), (1, 2, 1)) == 0, "exact tie")
    for row in [(1, 2), (2, 0, 0), (0, -1, 0), (False, 0, 0), (0, 0, 4)]:
        for f in (lambda x: order(x, (0, 0, 0)), code):
            try:
                f(row)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad row not rejected")
    for rank in [-1, 24]:
        try:
            decode(rank)
        except ValueError:
            pass
        else:
            raise RuntimeError("invalid rank not rejected")
    print("PSE053 paper classes=24 comparisons=576 triples=13824")
    print("roundtrips=24 named=4 malformed=7")


if __name__ == "__main__":
    main()
