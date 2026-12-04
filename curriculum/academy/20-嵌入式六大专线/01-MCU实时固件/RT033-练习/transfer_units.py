from itertools import product
import json
import sys
import unittest


def contract(n, unit, peripheral, memory, increment=True):
    if n <= 0 or peripheral not in (1, 2, 4) or memory not in (1, 2, 4):
        raise ValueError("bad width or count")
    if unit == "peripheral_item":
        size = n * peripheral
    elif unit == "byte":
        size = n
    else:
        raise ValueError("unknown length unit")
    if size % peripheral or size % memory:
        return None
    per_items = size // peripheral
    mem_items = size // memory
    half = size // 2 if per_items % 2 == 0 and mem_items % 2 == 0 else None
    return dict(bytes=size, peripheral_items=per_items, memory_items=mem_items,
                memory_span=size if increment else memory, strict_half_byte=half)


def independent(n, unit, peripheral, memory, increment):
    # Simulate anonymous byte *positions*, never actual data or hardware access.
    if unit == "byte":
        letters = list(range(n))
        per_writes = [letters[k:k + peripheral] for k in range(0, n, peripheral)]
        if len(per_writes[-1]) != peripheral:
            return None
    else:
        per_writes = [list(range(k * peripheral, (k + 1) * peripheral))
                      for k in range(n)]
        letters = [byte for beat in per_writes for byte in beat]
    positions = []
    memory_cuts = {0}
    for at in range(0, len(letters), memory):
        vals = letters[at:at + memory]
        if len(vals) != memory:
            return None
        positions.extend(vals if increment else range(memory))
        memory_cuts.add(at + memory)
    mid_peripheral_cut = None
    if len(per_writes) % 2 == 0:
        boundary = per_writes[len(per_writes) // 2][0]
        if boundary in memory_cuts:
            mid_peripheral_cut = boundary
    return dict(bytes=len(letters), peripheral_items=len(per_writes),
                memory_items=len(positions) // memory,
                memory_span=max(positions) - min(positions) + 1,
                strict_half_byte=mid_peripheral_cut)


def report():
    return {
        "intended": contract(12, "byte", 2, 2),
        "mistyped": contract(12, "peripheral_item", 2, 2),
        "packed": contract(6, "peripheral_item", 2, 4),
        "partial_rejected": contract(5, "peripheral_item", 2, 4),
        "fixed_address": contract(12, "byte", 2, 2, False),
    }


class Tests(unittest.TestCase):
    def test_examples(self):
        r = report()
        self.assertEqual((r["intended"]["bytes"], r["mistyped"]["bytes"]), (12, 24))
        self.assertEqual((r["intended"]["strict_half_byte"],
                          r["mistyped"]["strict_half_byte"]), (6, 12))
        self.assertEqual(r["packed"], dict(bytes=12, peripheral_items=6, memory_items=3,
                         memory_span=12, strict_half_byte=None))
        self.assertIsNone(r["partial_rejected"])
        self.assertEqual(r["fixed_address"]["memory_span"], 2)

    def test_grid(self):
        n = 0
        for args in product(range(1, 49), ("byte", "peripheral_item"),
                            (1, 2, 4), (1, 2, 4), (False, True)):
            self.assertEqual(contract(*args), independent(*args))
            n += 1
        self.assertEqual(n, 1728)

    def test_reject(self):
        for args in [(0, "byte", 1, 1), (1, "byte", 3, 1), (1, "mystery", 1, 1)]:
            with self.assertRaises(ValueError):
                contract(*args)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
