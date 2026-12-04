import itertools
import unittest

from debounce import transitions, high_ticks


class SampleReview(unittest.TestCase):
    def test_phase_oracle(self):
        for start, width in itertools.product(range(4), range(17)):
            expected = tuple(t for t in range(0, 25, 4) if start <= t < start+width)
            self.assertEqual(high_ticks(start, start+width, 4), expected)
            series = [int(t in expected) for t in range(0, 25, 4)]
            rise = tuple(i*4 for i, level in transitions(series, 3) if level == 1)
            self.assertEqual(rise, expected[2:3])

    def test_word_oracle(self):
        for word in itertools.product((0, 1, None), repeat=6):
            choice = 0
            expected = []
            for i in range(2, 6):
                if word[i-2:i+1] == (1-choice,)*3:
                    choice = 1-choice
                    expected.append((i, choice))
            self.assertEqual(transitions(word, 3), tuple(expected))

    def test_boundaries(self):
        self.assertEqual(high_ticks(0, 8, 4), (0, 4))
        self.assertEqual(high_ticks(0, 9, 4), (0, 4, 8))
        self.assertEqual(high_ticks(1, 10, 4), (4, 8))
        self.assertEqual([len(high_ticks(s, s+12, 4)) for s in range(4)], [3]*4)
        self.assertEqual(transitions((1, 1, None, 1, 1), 3), ())
        self.assertEqual(transitions((1, 1, 1, 0, 0, 0), 3), ((2, 1), (5, 0)))

    def test_invalid(self):
        for args in ((0, 4, 0), (4, 3, 4)):
            with self.assertRaises(ValueError):
                high_ticks(*args)
        with self.assertRaises(ValueError):
            transitions([1, True, 1], 3)


if __name__ == "__main__":
    unittest.main()
