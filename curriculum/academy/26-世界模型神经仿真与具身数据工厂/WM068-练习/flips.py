from collections import Counter
from fractions import Fraction as F
from itertools import product

BLOCKS = ((-4, -4, -4), (-3, -3), (-2,), (1, 1, 1, 1))

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def by_bits(mags):
    need(bool(mags), "empty")
    return Counter(sum(s*x for s, x in zip(sign, mags))
                   for sign in product((-1, 1), repeat=len(mags)))

def by_convolution(mags):
    need(bool(mags), "empty")
    c = Counter({0: 1})
    for x in mags:
        nxt = Counter()
        for total, count in c.items():
            nxt[total+x] += count
            nxt[total-x] += count
        c = nxt
    return c

def tail(c, observed, direction):
    need(bool(c), "empty")
    if direction == "two":
        extreme = lambda z: abs(z) >= abs(observed)
    elif direction == "left":
        extreme = lambda z: z <= observed
    else:
        raise ValueError("direction")
    return F(sum(n for z, n in c.items() if extreme(z)), sum(c.values()))

def validate_assignment(blocks, signs):
    need(tuple(map(len, blocks)) == tuple(map(len, signs)), "shape")
    need(all(all(s in (-1, 1) for s in row) and len(set(row)) == 1
             for row in signs), "blocked_assignment")

def reject(fn, why):
    try:
        fn()
    except ValueError as e:
        need(str(e) == why, "wrong_rejection")
    else:
        raise ValueError("bad_accept")

def main():
    averages = tuple(F(sum(b), len(b)) for b in BLOCKS)
    need(averages == (-4, -3, -2, 1), "paper")
    seq = tuple(x for block in BLOCKS for x in block)
    need(sum(averages)/4 == -2 and F(sum(seq), len(seq)) == F(-8, 5), "estimands")
    d = by_bits(tuple(map(abs, averages)))
    need(d == by_convolution(tuple(map(abs, averages))) ==
         {-10: 1, -8: 1, -6: 1, -4: 2, -2: 2, 0: 2,
            2: 2, 4: 2, 6: 1, 8: 1, 10: 1}, "histogram")
    need(tail(d, -8, "two") == F(1, 4) and tail(d, -8, "left") == F(1, 8), "block_tail")
    sums = tuple(sum(b) for b in BLOCKS)
    weighted = by_bits(tuple(map(abs, sums)))
    row = by_bits(tuple(map(abs, seq)))
    need(weighted == by_convolution(tuple(map(abs, sums)))
         and row == by_convolution(tuple(map(abs, seq))), "paths")
    need(tail(weighted, -16, "two") == F(3, 8) and tail(row, -16, "two") == F(5, 64), "weight_comparison")
    validate_assignment(BLOCKS, ((1, 1, 1), (-1, -1), (1,), (-1, -1, -1, -1)))
    reject(lambda: validate_assignment(BLOCKS, ((1, -1, 1), (1, 1), (1,), (1, 1, 1, 1))),
           "blocked_assignment")
    reject(lambda: validate_assignment(BLOCKS, ((1, 1),)), "shape")
    reject(lambda: tail(d, -8, "both"), "direction")
    reject(lambda: by_bits(()), "empty")
    print("four blocks: mean -2; ten rows: mean -8/5")
    print("block-equal tails two=1/4 left=1/8; 16 block assignments")
    print("row-weighted, correct block flips:", tail(weighted, -16, "two"))
    print("same row statistic, INVALID row flips:", tail(row, -16, "two"))
    print("fictional assignment model; four bad inputs rejected")

if __name__ == "__main__":
    main()
