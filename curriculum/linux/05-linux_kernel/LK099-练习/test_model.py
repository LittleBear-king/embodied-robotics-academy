from itertools import combinations_with_replacement, product
from pathlib import Path
import subprocess
import sys
import unittest

from model import EXPECTED, classify, input_matches, launch, measure, report

FILES = Path(__file__).resolve().parent


class Replay(unittest.TestCase):
    def test_frozen_and_hand_values(self):
        raw = (FILES / "cases.json").read_bytes()
        self.assertTrue(input_matches(raw))
        self.assertFalse(input_matches(raw + b"\n"))
        self.assertEqual(report(raw), b'{"holes":{"busy":3,"max":1,"service":3},'
                         b'"overlap":{"busy":7,"max":3,"service":13}}\n')

    def test_explicit_negative_outcomes(self):
        good = (0, b"", EXPECTED)
        wrong = (0, b"", b"")
        self.assertEqual(classify(False, good, good), "input")
        self.assertEqual(classify(True, None, None), "missing")
        self.assertEqual(classify(True, wrong, wrong), "expectation")
        self.assertEqual(classify(True, good, (1, b"", EXPECTED)), "exit")
        self.assertEqual(classify(True, good, (0, b"note", EXPECTED)), "diagnostic")
        self.assertEqual(classify(True, good, (0, b"", EXPECTED + b"\n")), "diff")

    def test_independent_supervision_matrix(self):
        options = [None, *product((0, 2), (b"", b"d"), (EXPECTED, b"x", b""))]
        count = passed = 0
        for pin, left, right in product((False, True), options, options):
            baseline = (0, b"", EXPECTED)
            expected = (pin, left, right) == (True, baseline, baseline)
            actual = classify(pin, left, right) == "pass"
            self.assertEqual(actual, expected)
            count += 1
            passed += actual
        self.assertEqual((count, passed), (338, 1))

    def test_independent_slot_enumeration(self):
        options = [list(pair) for pair in combinations_with_replacement(range(5), 2)]
        count = 0
        for triple in product(options, repeat=3):
            slots = [sum(left <= t < right for left, right in triple) for t in range(4)]
            ref = dict(busy=sum(v > 0 for v in slots), service=sum(slots), max=max(slots))
            self.assertEqual(measure(list(triple)), ref)
            count += 1
        self.assertEqual(count, 3375)
        self.assertEqual(measure([]), dict(busy=0, service=0, max=0))

    def test_worker_malformed_is_not_optimized_away(self):
        bad = b'{"holes":[[1,0]],"overlap":[]}'
        for optimize in (False, True):
            self.assertEqual(launch(bad, optimize), (2, b"invalid paper input\n", b""))

    def test_supervisor_cross_directory_and_modes(self):
        script = str(FILES / "model.py")
        for flag, cwd in product(("-IB", "-IOB"), (FILES, FILES.anchor)):
            p = subprocess.run([sys.executable, flag, script], cwd=cwd, timeout=8,
                               capture_output=True, check=False)
            self.assertEqual((p.returncode, p.stderr, p.stdout), (0, b"", EXPECTED))


if __name__ == "__main__":
    unittest.main()
