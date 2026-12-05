from dataclasses import replace
from itertools import product
import unittest
from paper_failures import archive, Evidence, Witness, FIELDS


def notes(values):
    return [Witness(key, "a", "card-a", 3, 2 if i == 0 else 4, True, value)
            for i, (key, value) in enumerate(zip(FIELDS, values)) if value is not None]


def literals(values, required):
    if any(v is not None and v is not r for v, r in zip(values, required)):
        return "ruled_out"
    return "unknown" if None in values else "proved"


class PaperDocket(unittest.TestCase):
    def test_named_stories(self):
        self.assertEqual(archive(notes((True, False, True, False, False))),
                         Evidence("proved", "ruled_out", "ruled_out", "loss_review"))
        self.assertEqual(archive(notes((False, False, None, None, False))),
                         Evidence("ruled_out", "proved", "ruled_out", "acquisition_review"))
        self.assertEqual(archive(notes((True, True, None, False, True))),
                         Evidence("ruled_out", "ruled_out", "proved", "contact_review"))
        self.assertEqual(archive(notes((True, False, True, False, True))).docket,
                         "multiple_review")
        self.assertEqual(archive(notes((True, False, True, True, False))).drop,
                         "ruled_out")

    def test_independent_literal_reference_and_monotonicity(self):
        trials = 0
        for pre, late, dep, plan, bot in product((None, False, True), repeat=5):
            values = pre, late, dep, plan, bot
            r = archive(notes(values))
            expected = (literals(values[:4], (True, False, True, False)),
                        literals(values[:2], (False, False)),
                        literals((bot,), (True,)))
            self.assertEqual((r.drop, r.empty, r.bottom), expected)
            for i, old in enumerate(values):
                if old is not None:
                    continue
                for v in (False, True):
                    safe = values[:i] + (v,) + values[i+1:]
                    after = archive(notes(safe))
                    for before, later in zip(expected, (after.drop, after.empty, after.bottom)):
                        self.assertTrue(before == "unknown" or before == later)
            trials += 1
        self.assertEqual(trials, 243)

    def test_ineligible_not_false(self):
        w = notes((True,))[0]
        for kwargs in ({"attempt": "wrong"}, {"target": "card-b"}, {"era": 2},
                       {"complete": False}, {"tick": 3}, {"fact": 1}, {"tick": True}):
            self.assertEqual(archive([replace(w, **kwargs)]),
                             Evidence("unknown", "unknown", "unknown", "more_evidence"))

    def test_conflict_not_duplicate_and_no_silent_priority(self):
        w = notes((True,))[0]
        other = replace(w, fact=False)
        for order in ([w, other], [other, w]):
            self.assertEqual(archive(order), Evidence("conflict", "conflict", "conflict",
                                                      "reconcile_evidence"))
        self.assertEqual(archive([w, w]), archive([w]))
        self.assertEqual(archive(notes((True, False, True, False, None))).docket,
                         "more_evidence")
