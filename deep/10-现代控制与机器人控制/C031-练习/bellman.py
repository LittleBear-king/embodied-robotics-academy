"""Finite-horizon scalar Bellman grid, synthetic; no external dependencies."""
from math import floor
import unittest

T = 1.0
RADIUS = 1.0
UMAX = 2.0


def exact(t, x):
    return x * x / (2 - t)


def exact_control(t, x):
    return -x / (2 - t)


def interpolate(table, x):
    if not -RADIUS <= x <= RADIUS:
        raise ValueError("successor outside state domain")
    n = (len(table) - 1) // 2
    z = (x + RADIUS) * n
    i = floor(z)
    if i == 2 * n:
        return table[-1]
    w = z - i
    return (1 - w) * table[i] + w * table[i + 1]


def solve(n, terminal_weight=1):
    if type(n) is not int or n < 1 or terminal_weight not in (0, 1):
        raise ValueError("unsupported fixture resolution or terminal scenario")
    dt = dx = du = 1.0 / n
    nodes = tuple(i * dx for i in range(-n, n + 1))
    controls = tuple(j * du for j in range(-2 * n, 2 * n + 1))
    # Precompute each admissible branch as two state indices and nonnegative weights.
    branches = [[] for x in nodes]
    for i, x in enumerate(nodes):
        for u in controls:
            y = x + dt * u
            if -RADIUS <= y <= RADIUS:
                z = min(2 * n, (y + RADIUS) * n)  # endpoint roundoff only
                k = min(2 * n - 1, floor(z))
                branches[i].append((k, z - k, dt * u * u, u))
    values = [None] * n + [[terminal_weight * x * x for x in nodes]]
    actions = [None] * n
    for k in reversed(range(n)):
        post = values[k + 1]
        row = [min((cost + (1 - w) * post[i] + w * post[i + 1], abs(u), u)
                   for i, w, cost, u in options) for options in branches]
        values[k] = [v for v, _, _ in row]
        actions[k] = [u for _, _, u in row]
    return nodes, values, actions


def max_certificate_error(n, nodes, values):
    return max(abs(v - exact(k / n, x))
               for k, row in enumerate(values) for x, v in zip(nodes, row))


def discrete_zero_residual_example():
    # For an identically zero continuation, zero control attains min cost zero.
    n = 8
    nodes, values, actions = solve(n, terminal_weight=0)
    assert all(v == 0 for row in values for v in row)
    assert all(u == 0 for row in actions for u in row)
    true_cost = nodes[-1] ** 2
    return values[0][-1], true_cost, exact(0, nodes[-1])


class CourseTest(unittest.TestCase):
    def test_terminal_and_exact_feedback(self):
        self.assertEqual(exact(1, -1), 1)
        self.assertEqual(exact_control(0, 1), -0.5)
        # Constant optimal action from (0,1) ends at x=1/2.
        self.assertEqual((1 - 0.5)**2 + (-0.5)**2, exact(0, 1))

    def test_boundary_and_linear_interpolant(self):
        a = [4, 1, 0, 1, 4]
        self.assertEqual(interpolate(a, -1), 4)
        self.assertEqual(interpolate(a, 1), 4)
        self.assertEqual(interpolate(a, 0.25), 0.5)
        for x in (-1.01, 1.01):
            with self.assertRaises(ValueError):
                interpolate(a, x)

    def test_grid_terminal_exact_and_center(self):
        n = 16
        xs, val, act = solve(n)
        self.assertEqual(val[-1], [x*x for x in xs])
        self.assertTrue(all(row[n] == 0.0 for row in val))
        self.assertTrue(all(row[n] == 0.0 for row in act))
        self.assertTrue(all(abs(a-b) < 1e-12 for row in val for a,b in zip(row, reversed(row))))
        self.assertTrue(all(row[-1] <= 0 <= row[0] for row in act))

    def test_refinement_and_bounds(self):
        err = []
        for n in (8, 16, 32):
            xs, val, _ = solve(n)
            err.append(max_certificate_error(n, xs, val))
            self.assertLessEqual(err[-1], 1/(4*n) + 1/(2*n*n) + 1e-12)
            self.assertGreaterEqual(min(v-exact(k/n,x)
                                        for k,row in enumerate(val) for x,v in zip(xs,row)), -1e-12)
        self.assertGreater(err[0], err[1])
        self.assertGreater(err[1], err[2])

    def test_wrong_terminal_changes_problem(self):
        self.assertEqual(discrete_zero_residual_example(), (0.0, 1.0, 0.5))


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--demo"]:
        for n in (8,16,32):
            xs, val, act = solve(n)
            print(n, "max_error", max_certificate_error(n, xs, val),
                  "V(0,1)", val[0][-1], "u_grid(0,1)", act[0][-1])
        print("wrong terminal: grid value, actual cost of its policy, true optimum",
              discrete_zero_residual_example())
    else:
        unittest.main()
