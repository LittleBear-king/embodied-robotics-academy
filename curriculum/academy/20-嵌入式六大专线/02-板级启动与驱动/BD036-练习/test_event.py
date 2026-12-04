import itertools
import unittest

from event import deliver


class EventReview(unittest.TestCase):
    def test_oracle(self):
        for names in itertools.permutations("RGEC"):
            positions = {name: i for i, name in enumerate(names)}
            opening = max(positions["R"], positions["G"])
            event, clear = positions["E"], positions["C"]
            expected_immediate = event > opening
            expected_retained = not (event < clear < opening)
            self.assertEqual(deliver(names, False), expected_immediate)
            self.assertEqual(deliver(names, True), expected_retained)

    def test_exact_cases(self):
        for cases, expect in (("ECRG", (False, False)), ("CERG", (False, True)),
                              ("ERGC", (False, True)), ("RGEC", (True, True))):
            self.assertEqual(tuple(deliver(cases, option) for option in (False, True)), expect)

    def test_census(self):
        paired = [tuple(deliver(names, choose) for choose in (False, True))
                  for names in itertools.permutations("RGEC")]
        self.assertEqual((paired.count((True, True)), paired.count((False, True)),
                          paired.count((False, False)), paired.count((True, False))), (8, 10, 6, 0))

    def test_invalid(self):
        for names in ("RGC", "RREC", "RGEX"):
            with self.assertRaises(ValueError):
                deliver(names, True)


if __name__ == "__main__":
    unittest.main()
