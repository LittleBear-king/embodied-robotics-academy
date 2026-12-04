import itertools
import unittest

from views import expand, recover, pair


class ViewReview(unittest.TestCase):
    def test_oracle(self):
        for addr, direction in itertools.product(range(128), (0, 1)):
            reference = int(f"{addr:07b}{direction}", 2)
            self.assertEqual(expand(addr, direction), reference)
            self.assertEqual(recover(reference), (addr, direction))

    def test_pair(self):
        for w, r in ((90, 91), (91, 90), (101, 102), (90, 90), (88, 91)):
            expected = { (90, 91): (45, "consistent"),
                         (91, 90): (45, "roles-differ"),
                         (101, 102): (None, "identities-differ"),
                         (90, 90): (45, "roles-differ"),
                         (88, 91): (None, "identities-differ") }[w, r]
            self.assertEqual(pair(w, r), expected)

    def test_view_difference(self):
        self.assertEqual(expand(90, 0), 180)
        self.assertEqual(recover(90), (45, 0))
        self.assertEqual(expand(127, 1), 255)
        self.assertEqual(recover(127), (63, 1))

    def test_invalid(self):
        for number, direction in ((-1, 0), (128, 1), (True, 0), (1, 2)):
            with self.assertRaises(ValueError):
                expand(number, direction)
        with self.assertRaises(ValueError):
            recover(256)


if __name__ == "__main__":
    unittest.main()
