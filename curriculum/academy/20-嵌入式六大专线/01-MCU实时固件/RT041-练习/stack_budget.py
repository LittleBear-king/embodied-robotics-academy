from itertools import product
import json
import sys
import unittest


def valid(fg, isrs, layout):
    if layout not in ("shared", "split") or any(n < 0 for n in fg):
        return False
    return all(entry >= 0 and all(n >= 0 for n in body) for entry, body in isrs)


def estimate(fg, isrs, layout):
    if not valid(fg, isrs, layout):
        raise ValueError("bad stack model")
    running = sum(fg)
    if layout == "shared":
        return running + sum(entry + sum(body) for entry, body in isrs), 0
    thread = running + (isrs[0][0] if isrs else 0)
    handler = sum(sum(body) for _, body in isrs) + sum(entry for entry, _ in isrs[1:])
    return thread, handler


def push_trace(fg, isrs, layout):
    if not valid(fg, isrs, layout):
        raise ValueError("bad stack model")
    stacks = ([], [])
    peak = [0, 0]
    undo = []
    order = [(0, frame) for frame in fg]
    origin = 0
    for entry, body in isrs:
        order.append((origin, entry))
        origin = 1 if layout == "split" else 0
        order.extend((origin, part) for part in body)
    for space, allocation in order:
        stacks[space].append(allocation)
        peak[space] = max(peak[space], sum(stacks[space]))
        undo.append(space)
    for space in reversed(undo):
        stacks[space].pop()
    return tuple(peak)


def allocation(peak, reserve, align):
    if min(peak, reserve) < 0 or align <= 0:
        raise ValueError("bad capacity policy")
    return ((peak + reserve + align - 1) // align) * align


def report():
    rows = [
        ("heavy_masked", (16, 24, 40), ()),
        ("middle_one", (16, 24, 24), ((16, (8, 16)),)),
        ("light_nested", (16, 24), ((16, (8, 16)), (16, (16, 16)))),
    ]
    out = {}
    for layout in ("shared", "split"):
        paths = {name: estimate(fg, isrs, layout) for name, fg, isrs in rows}
        peak = tuple(max(row[i] for row in paths.values()) for i in range(2))
        out[layout] = dict(paths=paths, peak=peak,
                           capacity=(allocation(peak[0], 8, 16),
                                     allocation(peak[1], 8, 16) if layout == "split" else 0))
    return out


class Tests(unittest.TestCase):
    def test_report(self):
        r = report()
        self.assertEqual(r["shared"]["peak"], (128, 0))
        self.assertEqual(r["shared"]["capacity"], (144, 0))
        self.assertEqual(r["split"]["peak"], (80, 72))
        self.assertEqual(r["split"]["capacity"], (96, 80))
        self.assertEqual(r["split"]["paths"]["light_nested"], (56, 72))

    def test_grid(self):
        n = 0
        for a, b, e1, e2, v1, v2, depth, layout in product(
                range(4), range(4), range(3), range(3), range(4), range(4),
                range(3), ("shared", "split")):
            fg = (a, b)
            isrs = ((e1, (v1, b)), (e2, (v2, a)))[:depth]
            self.assertEqual(estimate(fg, isrs, layout), push_trace(fg, isrs, layout))
            n += 1
        self.assertEqual(n, 13824)

    def test_invalid(self):
        for fn in (estimate, push_trace):
            for args in [((1, -1), (), "split"), ((1,), ((-1, (1,)),), "shared"),
                         ((1,), (), "guess")]:
                with self.assertRaises(ValueError):
                    fn(*args)
        with self.assertRaises(ValueError):
            allocation(80, 8, 0)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
