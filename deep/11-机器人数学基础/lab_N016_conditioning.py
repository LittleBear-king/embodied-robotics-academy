"""Offline exact-arithmetic exercises for N016; no device or data access."""
from fractions import Fraction as Q
from math import inf


def matvec(a, x):
    return [sum(t*v for t, v in zip(row, x, strict=True)) for row in a]


def vec_norm(x):
    return max(map(abs, x))


def mat_norm(a):
    return max(sum(map(abs, row)) for row in a)


def subtract(x, y):
    return [a-b for a, b in zip(x, y, strict=True)]


def factor(a):
    u = [list(map(Q, row)) for row in a]
    swap = abs(u[1][0]) > abs(u[0][0])
    if swap:
        u.reverse()
    if not u[0][0]:
        raise ValueError("singular pivot 1")
    multiplier = u[1][0]/u[0][0]
    u[1][1] -= multiplier*u[0][1]
    if not u[1][1]:
        raise ValueError("singular pivot 2")
    u[1][0] = Q(0)
    return u, swap, multiplier


def solve(factors, rhs):
    u, swap, m = factors
    b = list(map(Q, rhs))
    if swap:
        b.reverse()
    y = (b[1]-m*b[0])/u[1][1]
    return [(b[0]-u[0][1]*y)/u[0][0], y]


def exact_inverse(factors):
    return list(zip(solve(factors, (1, 0)), solve(factors, (0, 1))))


d = Q(1, 10**6)
a = [[1, 1], [1, 1+d]]
f = factor(a)
b = matvec(a, [1, 1])
b2 = [b[0], b[1]+d]
x = solve(f, b)
x2 = solve(f, b2)
ai = exact_inverse(f)
assert x == [1, 1] and x2 == [0, 2] and matvec(ai, b2) == x2
assert matvec(a, x2) == b2
assert mat_norm(a)*mat_norm(ai) == (2+d)**2/d
print("PASS 1 | kappa_inf", float(mat_norm(a)*mat_norm(ai)),
      "| relative input", float(d/vec_norm(b)), "| relative solution", 1)

residual = subtract(b, matvec(a, x2))
# Interpreted against the original RHS, not falsely against the perturbed RHS.
backward_rhs = vec_norm(residual)/vec_norm(b)
forward_relative = vec_norm(subtract(x, x2))/vec_norm(x)
assert residual == [0, -d] and backward_rhs < Q(1, 10**6)
assert forward_relative == 1
print("PASS 2 | small residual but 100% relative forward error")

a2 = [[0, 2], [3, 1]]
f2 = factor(a2)
assert f2[1]
for b3 in ([4, 7], [0, 3], [2, -1]):
    assert matvec(a2, solve(f2, b3)) == b3
try:
    factor([[1, 1], [1, 1]])
except ValueError as e:
    assert str(e) == "singular pivot 2"
else:
    raise AssertionError("rank-deficient case was not rejected")
print("PASS 3 | reuse factorization, permute RHS and reject a singular matrix")

k = 1000
scaled = [[k*t for t in row] for row in a]
assert mat_norm(scaled)*mat_norm(exact_inverse(factor(scaled))) == mat_norm(a)*mat_norm(ai)
assert solve(factor(scaled), [k*t for t in b]) == x
# Rounding away d changes the supplied matrix itself; it is not a solver fault.
rounded = [[float(t) for t in row] for row in [[1, 1], [1, 1+Q(1, 10**20)]]]
try:
    factor(rounded)
except ValueError:
    rounded_kappa = inf
else:
    raise AssertionError("expected the binary64 input to collapse")
assert rounded_kappa == inf
print("PASS 4 | common scaling preserves conditioning; input rounding can destroy rank")
