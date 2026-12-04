import itertools
import unittest
from model import assess, load


class ReviewTests(unittest.TestCase):
    def test_modes(self):
        data = load()
        expected = {"narrow": ("paper-adopt", [], []), "overbroad": ("reject", ["rights"], [])}
        self.assertEqual(data["baseline"]["fd"], 12)
        for mode, delta in data["modes"].items():
            row = dict(data["baseline"], **delta)
            self.assertEqual(row["fd"], 12)
            self.assertEqual(assess(data["contract"], row), expected[mode])

    def test_matrix(self):
        data = load()
        spec = [
            ("control_truncated", "control", True), ("attachments", "count", 2),
            ("operation", "purpose", "other"), ("object", "object", "other"),
            ("generation", "generation", 6), ("closed_on_exec", "containment", False),
            ("owned", "ownership", False), ("rights", "rights", ["read", "write"]),
        ]
        for states in itertools.product(range(3), repeat=8):
            patch = {key: (None if state == 1 else conflict)
                     for (key, gate, conflict), state in zip(spec, states) if state}
            expected = tuple([gate for (_, gate, _), state in zip(spec, states) if state == level]
                             for level in (2, 1))
            status = ("paper-adopt", "hold", "reject")[max(states)]
            self.assertEqual(assess(data["contract"], dict(data["baseline"], **patch)), (status, *expected))

    def test_edge_cases(self):
        data = load()
        base, c = data["baseline"], data["contract"]
        for delta, expected in [
            ({"fd": 44}, ("paper-adopt", [], [])),
            ({"rights": []}, ("reject", ["rights"], [])),
            ({"rights": ["read", "read"]}, ("reject", ["rights"], [])),
            ({"attachments": True}, ("reject", ["count"], [])),
            ({"closed_on_exec": 1}, ("reject", ["containment"], [])),
        ]:
            self.assertEqual(assess(c, dict(base, **delta)), expected)
