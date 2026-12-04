import itertools
import unittest
from model import load, review


class PolicyReviewTests(unittest.TestCase):
    def test_two_modes(self):
        c = load()
        outputs = [review(c["contract"], dict(c["baseline"], **delta)) for delta in c["modes"].values()]
        self.assertEqual(outputs, [("paper-pass", [], []), ("reject", ["work/publish"], [])])
        self.assertEqual([sum(r[3] for r in delta.get("rows", c["baseline"]["rows"])) for delta in c["modes"].values()], [3, 3])

    def test_matrix(self):
        c = load()
        cells = c["contract"]["cells"]
        for complete, states, audit in itertools.product((False, True), itertools.product(range(3), repeat=4), itertools.product((False, True), repeat=4)):
            rows = []
            failures, gaps = [], [] if complete else ["coverage"]
            for (phase, verb, action), state, logged in zip(cells, states, audit):
                dest = "/".join((phase, verb))
                if state == 1:
                    gaps.append(dest)
                    continue
                observed = action
                if state == 2:
                    observed = {"permit": "deny", "deny": "permit"}[action]
                    failures.append(dest)
                rows.append([phase, verb, observed, logged])
            # Independent severity rule based on generation indices, not model implementation.
            severity = max(max(states), int(not complete))
            wanted = ("paper-pass", "hold", "reject")[severity]
            trial = dict(c["baseline"], coverage="complete" if complete else "partial", rows=rows)
            self.assertEqual(review(c["contract"], trial), (wanted, failures, gaps))

    def test_scope_duplicates_and_extras(self):
        c = load()
        base, contract = c["baseline"], c["contract"]
        rows = base["rows"]
        for patch, expected in [
            ({"generation": 3}, ("reject", ["scope"], [])),
            ({"subject": None}, ("hold", [], ["scope"])),
            ({"rows": rows + [rows[0]]}, ("reject", ["prepare/measure"], [])),
            ({"rows": rows + [["other", "measure", "deny", False]]}, ("reject", ["other/measure"], [])),
            ({"rows": list(reversed(rows))}, ("paper-pass", [], [])),
        ]:
            self.assertEqual(review(contract, dict(base, **patch)), expected)
