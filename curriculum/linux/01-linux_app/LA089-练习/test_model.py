import itertools
import unittest
from model import load, review


class RollbackTests(unittest.TestCase):
    def test_modes(self):
        c = load()
        answers = [review(c["contract"], dict(c["base"], **patch)) for patch in c["modes"].values()]
        self.assertEqual(answers, [("paper-return", (), ()), ("reject", ("compatible",), ())])

    def test_matrix(self):
        d = load()
        steps = ("request", "drain", "exit", "old_probe")
        pairs = tuple(itertools.combinations(steps, 2))
        for times, a, b in itertools.product(itertools.product((None, 1, 4, 9, 10), repeat=4), (None, False, True), (None, False, True)):
            expected_bad, expected_gap = [], []
            trial = dict(zip(steps, times), compatible=a, ownership_clear=b)
            if any(all(trial[k] is not None for k in (first, second)) and trial[first] > trial[second] for first, second in pairs):
                expected_bad.append("order")
            if times[-1] == 10:
                expected_bad.append("deadline")
            for key in ("compatible", "ownership_clear"):
                if trial[key] is False:
                    expected_bad.append(key)
            expected_gap = [k for k, value in trial.items() if value is None]
            result = "reject" if expected_bad else "hold" if expected_gap else "paper-return"
            self.assertEqual(review(d["contract"], dict(d["base"], **trial)), (result, tuple(expected_bad), tuple(expected_gap)))

    def test_binding(self):
        d = load()
        for changes, wanted in [
            ({"round": 11}, ("reject", ("scope",), ())),
            ({"new": None}, ("hold", (), ("scope",))),
            ({"old": "other"}, ("reject", ("scope",), ())),
            ({"compatible": 1}, ("reject", ("compatible",), ())),
        ]:
            self.assertEqual(review(d["contract"], dict(d["base"], **changes)), wanted)
