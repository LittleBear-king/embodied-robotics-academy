from itertools import product
import json
import sys
import unittest


def bound(c, d, t, b, hp):
    if not (0 < d <= t and c > 0 and b >= 0
            and all(a > 0 and p > 0 for a, p in hp)):
        raise ValueError("outside exercise model")
    w = c + b
    chain = [w]
    while w <= d:
        next_w = c + b + sum(((w + p - 1) // p) * a for a, p in hp)
        if next_w == w:
            return w, chain
        w = next_w
        chain.append(w)
    return None, chain


def slots(c, d, b, hp):
    remaining = [0] * len(hp)
    marks = []
    for tick in range(d):
        for i, (cost, period) in enumerate(hp):
            if tick % period == 0:
                remaining[i] += cost
        if tick < b:
            marks.append("L")
        elif any(remaining):
            i = next(i for i, v in enumerate(remaining) if v)
            remaining[i] -= 1
            marks.append(str(i))
        else:
            c -= 1
            marks.append("X")
            if c == 0:
                return tick + 1, "".join(marks)
    return None, "".join(marks)


def report():
    result = []
    for b in range(4):
        r, chain = bound(2, 5, 8, b, [(1, 4)])
        _, trace = slots(2, 5, b, [(1, 4)])
        result.append(dict(block=b, response=r, chain=chain, trace=trace))
    return result


class Tests(unittest.TestCase):
    def test_witness(self):
        self.assertEqual(
            report(),
            [dict(block=0, response=3, chain=[2, 3], trace="0XX"),
             dict(block=1, response=4, chain=[3, 4], trace="L0XX"),
             dict(block=2, response=None, chain=[4, 5, 6], trace="LL0X0"),
             dict(block=3, response=None, chain=[5, 7], trace="LLL00")],
        )
        self.assertEqual(bound(2, 6, 8, 2, [(1, 4)]), (6, [4, 5, 6]))
        self.assertEqual(slots(2, 6, 2, [(1, 4)]), (6, "LL0X0X"))

    def test_scope(self):
        for example in [(2, 9, 8, 2, []), (2, 5, 8, -1, []),
                        (2, 5, 8, 0, [(1, 0)]), (0, 5, 8, 0, [])]:
            with self.assertRaises(ValueError):
                bound(*example)

    def test_enumeration(self):
        count = 0
        for c, d, b, a, p, e, q in product(
                range(1, 4), range(1, 9), range(4), range(1, 3),
                range(2, 6), range(1, 3), range(2, 6)):
            hp = [(a, p), (e, q)]
            self.assertEqual(bound(c, d, 8, b, hp)[0], slots(c, d, b, hp)[0])
            count += 1
        self.assertEqual(count, 6144)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
