from dataclasses import replace
from itertools import product
import unittest
from paper_matrix import DATA, METHODS, SCENES, SEEDS, evaluate, paired


class ClassroomWorksheet(unittest.TestCase):
    def test_paired_contract(self):
        r = evaluate(DATA)
        self.assertEqual([r[x.scene, x.seed, x.method] for x in DATA], [
            "valid_path", "valid_path", "invalid_path", "timeout", "proved_blocked", "timeout",
            "valid_path", "invalid_path", "valid_path", "unsupported_empty",
            "proved_blocked", "proved_blocked"])
        self.assertEqual(paired(r), {(True, True): 2, (True, False): 1,
                                     (False, True): 2, (False, False): 1})
        self.assertEqual(r, evaluate(reversed(DATA)))

    def test_budget_sweep_separate_scene_oracle(self):
        # For these canned candidates only, proof uses the hand-written route
        # types and independent crossing of the middle column.
        pass_paths = {("plain", 11, "A"), ("plain", 29, "A"),
                      ("plain", 11, "B"), ("mark", 11, "B"), ("mark", 29, "A")}
        empty_results = {("mark", 29, "B")}
        keys = tuple(product(SCENES, SEEDS, METHODS))
        for budget in range(9):
            for change in range(-1, 7):
                notes = tuple(replace(n, cost=max(0, n.cost+change)) for n in DATA)
                actual = evaluate(notes, budget=budget)
                costs = {(n.scene, n.seed, n.method): n.cost for n in notes}
                for key in keys:
                    if costs[key] >= budget+1:
                        oracle = "timeout"
                    elif key in pass_paths:
                        oracle = "valid_path"
                    elif key in empty_results:
                        oracle = "unsupported_empty"
                    elif key[0] == "wall":
                        oracle = "proved_blocked"
                    else:
                        oracle = "invalid_path"
                    self.assertEqual(actual[key], oracle)

    def test_invalid_matrix(self):
        for records in (DATA[:-1], DATA + (DATA[0],),
                        (replace(DATA[0], seed=3),)+DATA[1:],
                        (replace(DATA[0], cost=True),)+DATA[1:],
                        (replace(DATA[0], cost=-1),)+DATA[1:]):
            with self.assertRaises(ValueError):
                evaluate(records)
        for b in (True, -1, 1.25):
            with self.assertRaises(ValueError):
                evaluate(DATA, budget=b)

    def test_boundary_and_malformed_paths(self):
        for route in ((), ((0, 1), (4, 1)),
                      ((0, 1), (1, False), (4, 1)),
                      ((0, 1), (1, 1), (1, 1), (2, 1), (3, 1), (4, 1))):
            record = replace(DATA[0], route=route, cost=5)
            self.assertEqual(evaluate((record,)+DATA[1:])["plain", 11, "A"], "invalid_path")
            self.assertEqual(evaluate((replace(record, cost=6),)+DATA[1:])["plain", 11, "A"],
                             "timeout")
        self.assertEqual(evaluate(DATA, budget=4)["plain", 29, "A"], "timeout")
