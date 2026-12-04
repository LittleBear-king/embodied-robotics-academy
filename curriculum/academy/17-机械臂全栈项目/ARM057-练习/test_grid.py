from itertools import pairwise, product
import unittest
from paper_grid import paper_plan


def independently_measure(block):
    unseen = set(product(range(7), range(5))) - block
    if not {(0, 2), (6, 2)} <= unseen:
        return "input_rejected", None
    layer = {(0, 2)}
    unseen -= layer
    depth = 0
    while layer:
        if (6, 2) in layer:
            return "verified_candidate", depth
        layer = {b for b in unseen
                 if any(abs(a[0]-b[0])+abs(a[1]-b[1]) == 1 for a in layer)}
        unseen -= layer
        depth += 1
    return "graph_exhausted", None


class PaperGrid(unittest.TestCase):
    def test_paired_case_matrix(self):
        cases = [
            (set(), [('verified_candidate', 7, 6),
                     ('verified_candidate', 25, 6), ('verified_candidate', 7, 6)]),
            ({(3, 2)}, [('candidate_blocked', 4, None),
                        ('verified_candidate', 33, 8), ('verified_candidate', 9, 8)]),
            ({(3, 1), (3, 2), (3, 3)}, [('candidate_blocked', 4, None),
                                       ('verified_candidate', 32, 10), ('verified_candidate', 16, 10)]),
            ({(3, i) for i in range(5)}, [('candidate_blocked', 4, None),
                                         ('graph_exhausted', 15, None), ('graph_exhausted', 15, None)]),
            ({(0, 2)}, [('input_rejected', 0, None)]*3),
        ]
        for blocked, matrix in cases:
            for mode, expected in zip(('direct', 'layers', 'astar'), matrix):
                r = paper_plan(blocked, mode)
                self.assertEqual((r.status, r.inspected, len(r.path)-1 if r.path else None),
                                 expected, (blocked, mode))

    def test_independent_layer_sets(self):
        cells = [(x, y) for x in (2, 3) for y in range(5)]
        for word in product((False, True), repeat=len(cells)):
            block = {p for p, used in zip(cells, word) if used}
            status, distance = independently_measure(block)
            for method in ('layers', 'astar'):
                got = paper_plan(block, method)
                self.assertEqual(got.status, status)
                if distance is None:
                    self.assertFalse(got.path)
                    continue
                self.assertEqual((got.path[0], got.path[-1]), ((0, 2), (6, 2)))
                self.assertEqual(len(got.path)-1, distance)
                for x, y in got.path:
                    self.assertTrue(0 <= x < 7 and 0 <= y < 5 and (x, y) not in block)
                for (x1, y1), (x2, y2) in pairwise(got.path):
                    self.assertEqual(abs(x1-x2)+abs(y1-y2), 1)

    def test_budget_not_exhaustion(self):
        for mode in ('layers', 'astar'):
            self.assertEqual(paper_plan(set(), mode, 0).status, 'budget_unknown')
            block = {(3, y) for y in range(5)}
            self.assertEqual(paper_plan(block, mode, 14).status, 'budget_unknown')
            self.assertEqual(paper_plan(block, mode, 15).status, 'graph_exhausted')
        self.assertEqual(paper_plan(set(), 'astar', 7).status, 'verified_candidate')
        self.assertEqual(paper_plan(set(), 'layers', 7).status, 'budget_unknown')

    def test_guard(self):
        for bad in (-1, 0.5, True):
            with self.assertRaises(ValueError):
                paper_plan(set(), 'astar', bad)
        with self.assertRaises(ValueError):
            paper_plan(set(), 'other')
