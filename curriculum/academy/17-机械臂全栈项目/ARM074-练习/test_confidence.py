from fractions import Fraction as F
from itertools import product
import unittest
from paper_confidence import PaperRow, Counts, tally


class PaperConfidence(unittest.TestCase):
    def test_frozen_calibrated_counterexample(self):
        rows = [PaperRow(F(9, 10), True, 2)]*9 + [PaperRow(F(9, 10), False, None)]
        rows += [PaperRow(F(4, 5), True, x) for x in (0, 1, -1, 0)]
        rows += [PaperRow(F(4, 5), False, None)]
        self.assertEqual(tally(rows, F(9, 10), 1), Counts(10, 9, 10, 9, 0, 10, 0))
        self.assertEqual(tally(rows, F(4, 5), 1), Counts(15, 13, 15, 13, 4, 11, 0))
        self.assertEqual(tally(rows[10:], 0, 1).identity_yes, 4)

    def test_independent_set_partitions(self):
        variants = [(True, 0), (True, 1), (True, 2), (True, None),
                    (False, 0), (None, 0)]
        n = 0
        for first, second, cutoff, tol in product(variants, variants, (F(1, 2), F(4, 5), 1),
                                                    (0, 1, 2)):
            rows = [PaperRow(F(9, 10), *first), PaperRow(F(4, 5), *second)]
            usable = {i for i, r in enumerate(rows) if cutoff <= r.score}
            yes = {i for i in usable if rows[i].identity is True}
            no = {i for i in usable if rows[i].identity is False}
            measured = {i for i in yes if rows[i].residual is not None}
            matches = {i for i in measured if -tol <= rows[i].residual <= tol}
            failed = no | (measured-matches)
            unknown = usable-(matches | failed)
            self.assertEqual(tally(rows, cutoff, tol),
                             Counts(len(usable), len(yes), len(yes|no),
                                    len(measured), len(matches), len(failed), len(unknown)))
            n += 1
        self.assertEqual(n, 324)

    def test_interval_overlap_not_decision_boundary(self):
        true = set(range(-10, 10))
        estimated = set(range(-8, 12))
        self.assertEqual(F(len(true & estimated), len(true | estimated)), F(9, 11))
        centers = (F(min(true)+max(true)+1, 2), F(min(estimated)+max(estimated)+1, 2))
        report = tally([PaperRow(1, True, centers[1]-centers[0])], 1, 1)
        self.assertEqual(report.joint_no, 1)
        self.assertEqual(tally([PaperRow(1, True, -1)], 1, 1).joint_yes, 1)

    def test_invalid_and_unknown(self):
        for row in (PaperRow(True, False, 0), PaperRow(1, 1, 0),
                    PaperRow(1, True, 1.0), PaperRow(F(11, 10), True, 0)):
            with self.assertRaises(ValueError):
                tally([row], 0, 1)
        self.assertEqual(tally([PaperRow(1, None, 0), PaperRow(1, True, None)], 0, 1),
                         Counts(2, 1, 1, 0, 0, 0, 2))
