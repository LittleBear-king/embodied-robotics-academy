"""Offline graph Laplacian lab (exact rational arithmetic, standard library)."""
from fractions import Fraction as Q
import unittest


def assemble(n, edges):
    """Edges are (tail, head, observation, weight), 0-based nodes."""
    rows, rhs = [dict() for _ in range(n)], [Q(0) for _ in range(n)]
    for i, j, d, w in edges:
        if not (0 <= i < n and 0 <= j < n) or i == j or w <= 0:
            raise ValueError("invalid edge endpoint or weight")
        d, w = Q(d), Q(w)
        for r, sr in ((i, -1), (j, 1)):
            rhs[r] += sr * w * d
            for c, sc in ((i, -1), (j, 1)):
                rows[r][c] = rows[r].get(c, Q(0)) + sr * sc * w
    return rows, rhs


def forces(rows, x):
    return [sum((w*x[j] for j, w in row.items()), Q(0)) for row in rows]


def sse(edges, x):
    return sum((Q(w)*(x[j]-x[i]-Q(d))**2 for i, j, d, w in edges), Q(0))


def components(rows):
    pending = set(range(len(rows)))
    groups = []
    while pending:
        i = min(pending)
        pending.remove(i)
        stack, group = [i], [i]
        while stack:
            j = stack.pop()
            fresh = [k for k, value in rows[j].items() if value and k in pending]
            pending.difference_update(fresh)
            stack.extend(fresh)
            group.extend(fresh)
        groups.append(tuple(sorted(group)))
    return groups


def fixed_solution(rows, rhs, pins):
    if any(i < 0 or i >= len(rows) for i in pins):
        raise ValueError("anchor outside graph")
    if any(not set(pins).intersection(group) for group in components(rows)):
        raise ValueError("at least one component has no anchor")
    keys = [i for i in range(len(rows)) if i not in pins]
    a = [[rows[i].get(j, Q(0)) for j in keys]
         + [rhs[i] - sum(rows[i].get(j, Q(0))*Q(v) for j, v in pins.items())]
         for i in keys]
    for c in range(len(keys)):
        pivot = next((r for r in range(c, len(keys)) if a[r][c]), None)
        if pivot is None:
            raise ValueError("singular reduced system")
        a[c], a[pivot] = a[pivot], a[c]
        div = a[c][c]
        a[c] = [x/div for x in a[c]]
        for r in range(len(keys)):
            if r != c:
                a[r] = [x-a[r][c]*y for x, y in zip(a[r], a[c])]
    sol = {**{i: Q(v) for i, v in pins.items()},
           **{i: a[r][-1] for r, i in enumerate(keys)}}
    return tuple(sol[i] for i in range(len(rows)))


CHAIN = [(0, 1, 2, 1), (1, 2, 3, 1)]
LOOP = CHAIN + [(0, 2, 6, 2)]


class Lab(unittest.TestCase):
    def test_manual_chain(self):
        rows, b = assemble(3, CHAIN)
        self.assertEqual(rows, [{0:1, 1:-1}, {0:-1, 1:2, 2:-1}, {1:-1, 2:1}])
        self.assertEqual(b, [-2, -1, 3])
        self.assertEqual(forces(rows, [1,1,1]), [0,0,0])
        self.assertEqual(fixed_solution(rows, b, {0:0}), (0,2,5))

    def test_energy_from_edges(self):
        rows, _ = assemble(3, LOOP)
        for x in ([3,-2,5], [0,0,0], [1,1,1], [-7,6,1]):
            self.assertEqual(sum(a*b for a,b in zip(x, forces(rows, x))),
                             sum(w*(x[j]-x[i])**2 for i,j,_,w in LOOP))

    def test_gauge_pins_keep_relative_fit(self):
        rows, b = assemble(3, LOOP)
        x = fixed_solution(rows, b, {0:0})
        y = fixed_solution(rows, b, {2:17})
        self.assertEqual(x, (0,Q(12,5),Q(29,5)))
        self.assertEqual(set(a-b for a,b in zip(x,y)), {Q(-56,5)})
        self.assertEqual(sse(LOOP,x), Q(2,5))
        self.assertEqual(sse(LOOP,y), Q(2,5))
        self.assertEqual(forces(rows, x), b)

    def test_two_inconsistent_hard_pins_change_fit(self):
        rows, b = assemble(3, LOOP)
        x = fixed_solution(rows, b, {0:0,2:5})
        self.assertEqual(x,(0,2,5))
        self.assertEqual(sse(LOOP,x), 2)
        self.assertNotEqual(forces(rows, x), b)

    def test_disconnected_counterexample(self):
        rows, b = assemble(3, CHAIN[:1])
        self.assertEqual(components(rows), [(0,1),(2,)])
        self.assertEqual(forces(rows,[1,1,0]), [0,0,0])
        self.assertEqual(forces(rows,[0,0,1]), [0,0,0])
        with self.assertRaises(ValueError):
            fixed_solution(rows,b,{0:0})
        self.assertEqual(fixed_solution(rows,b,{0:0,2:9}), (0,2,9))

    def test_reversal_and_duplicate_are_distinct(self):
        r, b = assemble(3, LOOP)
        self.assertEqual((r,b), assemble(3, [(j,i,-d,w) for i,j,d,w in LOOP]))
        self.assertNotEqual((r,b), assemble(3, LOOP+[LOOP[-1]]))
        with self.assertRaises(ValueError):
            assemble(3, [(0,2,7,0)])


if __name__ == "__main__":
    for tag, edges, anchor in (("chain", CHAIN, {0:0}), ("weighted loop", LOOP, {0:0}),
                               ("disconnected", CHAIN[:1], {0:0,2:9})):
        rows, b = assemble(3,edges)
        sol = fixed_solution(rows,b,anchor)
        print(tag, "Lx rhs", b, "components", components(rows),
              "estimate", tuple(map(str,sol)), "SSE", sse(edges,sol), flush=True)
    unittest.main(verbosity=2)
