import itertools
import unittest
from model import load, review


class PairTests(unittest.TestCase):
    def test_direct(self):
        case = load()
        modes = case["modes"]
        self.assertEqual(modes["paired"]["symbols"], modes["mixed"]["symbols"])
        self.assertEqual(review(case["receipt"], modes["paired"]), "paper-pair")
        self.assertEqual(review(case["receipt"], modes["mixed"]), "wrong-debug-bytes")

    def test_combinations(self):
        case = load()
        receipt = case["receipt"]
        row = case["modes"]["paired"]
        names = ("release", "build", "body", "debug_build", "debug")
        gates = ("release", "build", "body", "debug-build", "debug-bytes")
        symbol_variants = [[], [["step", 12]], [["step", 11]], [["step", 12], ["step", 12]], [["step", True]]]
        outcomes = ("missing-symbol", "paper-pair", "wrong-offset", "ambiguous-symbol", "wrong-offset")
        for states in itertools.product(range(3), repeat=5):
            for symbols, outcome in zip(symbol_variants, outcomes):
                trial = dict(row, symbols=symbols)
                for key, state in zip(names, states):
                    if state:
                        trial[key] = None if state == 1 else "other"
                first = next((k for k, state in enumerate(states) if state), None)
                expected = outcome if first is None else ("missing-" if states[first] == 1 else "wrong-") + gates[first]
                self.assertEqual(review(receipt, trial), expected, (states, symbols))
