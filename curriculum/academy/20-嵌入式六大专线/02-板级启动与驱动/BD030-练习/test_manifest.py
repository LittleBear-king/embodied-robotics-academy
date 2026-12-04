import itertools
import unittest

from manifest import canonical, compare


class ManifestReview(unittest.TestCase):
    def test_independent_grid(self):
        for made, first, second in itertools.product((None, 32, 48), repeat=3):
            generated = {} if made is None else {"clock.rate": made}
            observed = [("r", "active", "clock.rate", True, value)
                        for value in (first, second) if value is not None]
            expect_gen = {None: "missing", 32: "differs", 48: "matches"}[made]
            expect_obs = {
                (None, None): "missing", (None, 32): "differs", (32, None): "differs",
                (None, 48): "matches", (48, None): "matches", (32, 32): "differs",
                (48, 48): "matches", (32, 48): "conflict", (48, 32): "conflict",
            }[first, second]
            self.assertEqual(compare({"clock.rate": 48}, generated, "r", "active", observed),
                             ((("clock.rate", expect_gen, expect_obs),), ()))

    def test_determinism(self):
        entries = (("pin.owner", "app"), ("clock.rate", 48), ("clock.parent", "ref"))
        for row in itertools.permutations(entries):
            self.assertEqual(canonical(dict(row)), tuple(sorted(entries)))
        cards = (("r", "active", "pin.owner", True, "app"),
                 ("r", "active", "clock.rate", True, 48),
                 ("old", "active", "clock.rate", True, 32),
                 ("r", "debug", "clock.parent", True, "ref"))
        for row in itertools.permutations(cards):
            self.assertEqual(compare(dict(entries), dict(entries), "r", "active", (*row, row[0])),
                             ((("clock.parent", "matches", "missing"),
                               ("clock.rate", "matches", "matches"), ("pin.owner", "matches", "matches")), ()))

    def test_split(self):
        contract = {"clock.parent": "ref", "clock.rate": 48, "pin.owner": "app"}
        generated = {"clock.parent": "ref", "clock.rate": 32, "surplus": "label"}
        observed = (("r", "active", "clock.rate", True, 48),
                    ("r", "active", "clock.parent", True, "alternate"),
                    ("r", "active", "pin.owner", False, "app"),
                    ("r", "active", "surplus", True, "label"))
        self.assertEqual(compare(contract, generated, "r", "active", observed),
                         ((("clock.parent", "matches", "differs"),
                           ("clock.rate", "differs", "matches"), ("pin.owner", "missing", "missing")), ("surplus",)))

    def test_early_scope(self):
        observed = (("r", "active", "clock.rate", 1, 48),)
        self.assertEqual(compare({"clock.rate": 48}, {"clock.rate": 48}, "r", "active", observed),
                         ((("clock.rate", "matches", "missing"),), ()))


if __name__ == "__main__":
    unittest.main()
