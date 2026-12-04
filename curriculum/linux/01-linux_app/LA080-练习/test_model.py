import itertools
import unittest
from model import inspect, load, memory_counts


class HandoffTests(unittest.TestCase):
    def test_modes(self):
        case = load()
        expected = {
            "portable": ("paper-accept", [], []),
            "wrong-owner": ("reject", ["dependencies"], []),
            "memory-tight": ("reject", ["contiguous"], []),
            "old-notes": ("reject", ["notes"], []),
            "no-snapshot": ("hold", [], ["resident"]),
        }
        for mode, delta in case["modes"].items():
            self.assertEqual(inspect(case["contract"], dict(case["base"], **delta))[:3], expected[mode])

    def test_gates(self):
        case = load()
        c = case["contract"]
        base = case["base"]
        dimensions = [
            ("target", "target", "other"), ("batch", "batch", "other"), ("runtime", "runtime", "other"),
            ("interpreter", "interpreter", "other"), ("shelves", "dependencies", {"app": ["codec"]}),
            ("abi", "abi", 16), ("warmup", "warmup", 6), ("virtual", "virtual", 9),
            ("maps", "resident", {"parent": [0, 1, 2, 3], "child": [4, 5, 6, 7]}),
            ("holes", "contiguous", [3, 3]), ("notes", "notes", "other"),
        ]
        # Exhaustively combine four high-confusion dimensions; independently exercise all others.
        groups = [[dimensions[i] for i in (3, 4, 8, 10)]] + [[d] for d in dimensions]
        for group in groups:
            for states in itertools.product((0, 1, 2), repeat=len(group)):
                row = dict(base)
                expected = {1: [], 2: []}
                for state, (field, gate, wrong) in zip(states, group):
                    if state:
                        row[field] = None if state == 1 else wrong
                        expected[state].append(gate)
                kind = ("paper-accept", "hold", "reject")[max(states)]
                self.assertEqual(inspect(c, row)[:3], (kind, expected[2], expected[1]))

    def test_map_reference(self):
        for a, b in itertools.product(range(16), repeat=2):
            ma = [i for i in range(4) if a & (1 << i)]
            mb = [i for i in range(4) if b & (1 << i)]
            output = memory_counts({"parent": ma, "child": mb})
            twice = [0, 0]
            unique = 0
            private = [0, 0]
            for page in range(4):
                owners = [i for i, mask in enumerate((a, b)) if mask & (1 << page)]
                if owners:
                    unique += 1
                    for owner in owners:
                        twice[owner] += 2 // len(owners)
                    if len(owners) == 1:
                        private[owners[0]] += 1
            pss = [str(x // 2) if x % 2 == 0 else f"{x}/2" for x in twice]
            self.assertEqual(output, dict(unique=unique, rss=[len(ma), len(mb)], pss=pss, private=private))
