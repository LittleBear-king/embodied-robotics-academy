def count(rows):
    seen = set()
    frame = [0, 0, 0, 0]
    for identity, expected, got in rows:
        if not identity or identity in seen or expected not in (0, 1) or got not in (0, 1):
            raise ValueError("invalid card")
        seen.add(identity)
        frame[2 * expected + got] += 1
    return tuple(frame)


def verify(name, condition):
    if not condition:
        raise RuntimeError(name)
    print(name, "ok")


cards = [("A", 0, 0), ("B", 0, 0), ("C", 0, 1),
         ("D", 1, 0), ("E", 1, 1), ("F", 1, 1), ("G", 1, 1)]
answer = count(cards)
verify("anchor", answer == (2, 1, 1, 3))
verify("permutation", count(cards[::-1]) == answer)
first, second = count(cards[::2]), count(cards[1::2])
verify("disjoint-union", tuple(a + b for a, b in zip(first, second)) == answer)
flipped = count([(i, 1 - e, 1 - p) for i, e, p in cards])
verify("joint-complement", flipped == answer[::-1])
prediction_flipped = count([(i, e, 1 - p) for i, e, p in cards])
verify("prediction-complement", prediction_flipped == (1, 2, 3, 1))
verify("diagonal-change", (sum(answer[::3]), sum(prediction_flipped[::3])) == (5, 2))
try:
    count(cards + cards[:1])
except ValueError:
    verify("reject-overlap", True)
else:
    verify("reject-overlap", False)
verify("empty-neutral", count([]) == (0, 0, 0, 0))
verify("asymmetric-anchor", count([("Z", 0, 1)]) == (0, 1, 0, 0))
# Constant-zero mutant satisfies the relative identities on vectors.
zero = (0, 0, 0, 0)
verify("mutant-relative-blind", zero == zero[::-1] and zero == tuple(a+b for a,b in zip(zero,zero)))
verify("mutant-absolute-caught", zero != answer and sum(zero) != len(cards))
