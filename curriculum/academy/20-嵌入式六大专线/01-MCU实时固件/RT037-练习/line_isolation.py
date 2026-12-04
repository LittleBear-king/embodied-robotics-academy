from itertools import product
import json
import sys
import unittest


def enclosure(line, start, size):
    if line <= 0 or min(start, size) < 0:
        raise ValueError("bad interval")
    if size == 0:
        return None
    lower = (start // line) * line
    upper = ((start + size + line - 1) // line) * line
    return lower, upper


def overlap(a, b):
    return a is not None and b is not None and max(a[0], b[0]) < min(a[1], b[1])


def review(line, s1, n1, s2, n2):
    a = enclosure(line, s1, n1)
    b = enclosure(line, s2, n2)
    ia = (s1, s1 + n1) if n1 else None
    ib = (s2, s2 + n2) if n2 else None
    return dict(a=a, b=b, bytes_overlap=overlap(ia, ib), lines_overlap=overlap(a, b),
                neighbor_bytes=0 if a is None else max(0, min(a[1], s2+n2)-max(a[0], s2)))


def reference(line, s1, n1, s2, n2):
    xa = set(range(s1, s1 + n1))
    xb = set(range(s2, s2 + n2))
    la = {x // line for x in xa}
    lb = {x // line for x in xb}
    aa = None if not la else (min(la) * line, (max(la)+1) * line)
    bb = None if not lb else (min(lb) * line, (max(lb)+1) * line)
    return dict(a=aa, b=bb, bytes_overlap=bool(xa & xb), lines_overlap=bool(la & lb),
                neighbor_bytes=sum(b // line in la for b in xb))


def report():
    return {
        "same_line": review(16, 0, 12, 12, 4),
        "separate_lines": review(16, 0, 12, 16, 4),
        "aligned_base_not_enough": review(16, 16, 20, 36, 4),
        "misaligned_two_ends": review(16, 14, 6, 20, 6),
        "empty": review(16, 15, 0, 14, 8),
    }


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual(r["same_line"], dict(a=(0, 16), b=(0, 16), bytes_overlap=False,
                         lines_overlap=True, neighbor_bytes=4))
        self.assertFalse(r["separate_lines"]["lines_overlap"])
        self.assertEqual(r["aligned_base_not_enough"]["a"], (16, 48))
        self.assertTrue(r["aligned_base_not_enough"]["lines_overlap"])
        self.assertEqual(r["misaligned_two_ends"]["a"], (0, 32))
        self.assertIsNone(r["empty"]["a"])

    def test_grid(self):
        count = 0
        for line, sa, na, sb, nb in product((1, 2, 3, 4, 8, 16),
                                            range(12), range(8),
                                            range(12), range(8)):
            self.assertEqual(review(line, sa, na, sb, nb), reference(line, sa, na, sb, nb))
            count += 1
        self.assertEqual(count, 55296)

    def test_reject(self):
        for args in [(0, 1, 2), (4, -1, 2), (4, 1, -2)]:
            with self.assertRaises(ValueError):
                enclosure(*args)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
