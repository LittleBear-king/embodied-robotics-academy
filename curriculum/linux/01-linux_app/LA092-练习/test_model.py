import itertools
import unittest
from model import load, replay


class ReaderTests(unittest.TestCase):
    def test_fixed(self):
        d = load()
        found = [replay(d["contract"], d["parts"] + tail) for tail in d["modes"].values()]
        self.assertEqual(found, [("paper-accepted", {"round":7,"id":"trial-A","kind":"receipt","count":4}), ("truncated", None)])

    def test_permutations_and_prefixes(self):
        d = load()
        seen = 0
        for arrangement in itertools.permutations(d["parts"][1:]):
            row = [["head"], *arrangement]
            for prefix in range(len(row)+1):
                chunk = row[:prefix]
                states = ("await-head", "empty", "expected-head") if prefix == 0 else (
                    "collect", "truncated", "paper-accepted" if prefix == len(row) else "shape")
                for suffix, state in zip(([], [["eof"]], [["end"]]), states):
                    result, receipt = replay(d["contract"], chunk + suffix)
                    self.assertEqual(result, state)
                    self.assertEqual(receipt is not None, state == "paper-accepted")
                    seen += 1
        self.assertEqual(seen, 17280)

    def test_negatives(self):
        d = load()
        head = d["parts"]
        for tokens, expected in [
            (head + [head[1], ["end"]], "duplicate-field"),
            (head + [["field","memo","paper"],["end"]], "shape"),
            (head + [["head"],["end"]], "unexpected"),
            (head + [["end"],["end"]], "trailing"),
            (head + [["end"],["eof"]], "trailing"),
            (head + [["end"],["head"]], "trailing"),
            ([["eof"],["head"]], "trailing"),
            (head[:-1] + [["field","amount",True],["end"]], "amount"),
            (head[:1] + [["field","version","rb-v2"]] + head[2:] + [["end"]], "version"),
        ]:
            self.assertEqual(replay(d["contract"], tokens), (expected, None))
