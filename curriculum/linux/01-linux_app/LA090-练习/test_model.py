import itertools
import unittest
from model import load, review


class DrillTests(unittest.TestCase):
    def test_modes(self):
        d = load()
        states = []
        counts = []
        for patch in d["modes"].values():
            trial = dict(d["base"], **patch)
            states.append(review(d["contract"], trial))
            counts.append([sum(s == label for _, s in trial["ledger"]) for label in ("done", "handed")])
        self.assertEqual(counts, [[2, 1], [2, 1]])
        self.assertEqual(states, [("paper-accept", [], []), ("reject", ["ledger"], ["ledger"])])

    def test_matrix(self):
        d = load()
        spec = [
            ("rights", "rights", ["read", "write"]), ("decision", "effect", "permit"),
            ("event", "event", {"result": "restored", "memo": "paper"}), ("readiness", "readiness", [2, 4, 10]),
            ("limits", "limits", [8, 8, 12]), ("cpu", "clock", [7, 15]),
            ("overhead", "overhead", [0, 0, 6]), ("tail", "tail", [3, 8, 9]),
            ("rollback", "rollback", [1, 4, 6, 10]), ("compatible", "compatible", False),
        ]
        for states in itertools.product(range(3), repeat=len(spec)):
            patch = {key: None if state == 1 else wrong for (key, _, wrong), state in zip(spec, states) if state}
            invalid = [name for (_, name, _), state in zip(spec, states) if state == 2]
            gaps = [name for (_, name, _), state in zip(spec, states) if state == 1]
            wanted = ("paper-accept", "hold", "reject")[max(states)]
            self.assertEqual(review(d["contract"], dict(d["base"], **patch)), (wanted, invalid, gaps))

    def test_scope_and_ledger(self):
        d = load()
        for patch, expected in [
            ({"round":20}, ("reject", ["round"], [])),
            ({"round":None}, ("hold", [], ["round"])),
            ({"audit":False}, ("paper-accept", [], [])),
            ({"ledger":[["a","done"],["b","handed"]]}, ("hold", [], ["ledger"])),
            ({"ledger":[["a","done"],["b","done"],["c","other"]]}, ("reject", ["ledger"], [])),
            ({"ledger":[["c","handed"],["b","done"],["a","done"]]}, ("paper-accept", [], [])),
        ]:
            self.assertEqual(review(d["contract"], dict(d["base"], **patch)), expected)
