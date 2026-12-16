"""Fictional school card sequence counts: no equipment or external observations."""
from collections import Counter
from itertools import product
import json

MOTIF = "ABA"


def brute(n):
    groups = Counter()
    for draw in product("AB", repeat=n):
        word = "".join(draw)
        count = sum(word[i:i+3] == MOTIF for i in range(n - 2))
        groups[count] += 1
    return dict(groups)


def prefixes(n):
    pockets = {("", 0): 1}
    for _ in range(n):
        upcoming = Counter()
        for (tail, count), copies in pockets.items():
            for token in "AB":
                book = tail + token
                next_count = count + int(book == MOTIF)
                next_tail = next(p for p in ("AB","A","") if book.endswith(p))
                upcoming[(next_tail,next_count)] += copies
        pockets = upcoming
    groups = Counter()
    for (_, count), copies in pockets.items():
        groups[count] += copies
    return dict(groups)


def main():
    expected = {0:{0:1}, 2:{0:4}, 3:{0:7,1:1}, 4:{0:12,1:4},
                5:{0:21,1:10,2:1}}
    for n in range(13):
        direct, tracked = brute(n), prefixes(n)
        if direct != tracked or sum(tracked.values()) != 2**n:
            raise RuntimeError(n)
        if n in expected and direct != expected[n]:
            raise RuntimeError("hand fixture")
    print(json.dumps({"named_lengths":expected,"checked_lengths":13,
                      "sequence_crosscheck":sum(2**i for i in range(13))},sort_keys=True))


if __name__=="__main__":
    main()
