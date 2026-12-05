"""Coordinate identities for fixed synthetic right-handed integer frames only."""
from itertools import permutations, product


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def act(t, p):
    r, v = t
    return tuple(dot(row, p)+d for row, d in zip(r, v))


def join(a, b):
    ra, ta = a
    rb, tb = b
    return tuple(tuple(dot(row, col) for col in zip(*rb)) for row in ra), act(a, tb)


def invert(t):
    r, v = t
    rt = tuple(zip(*r))
    return rt, tuple(-dot(row, v) for row in rt)


I = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
ZERO = (0, 0, 0)
RX = ((1, 0, 0), (0, 0, -1), (0, 1, 0))
RY = ((0, 0, 1), (0, 1, 0), (-1, 0, 0))
RZ = ((0, -1, 0), (1, 0, 0), (0, 0, 1))


def observe_on(hand, hand_camera, base_target):
    return join(invert(hand_camera), join(invert(hand), base_target))


def observe_off(hand, base_camera, hand_target):
    return join(invert(base_camera), join(hand, hand_target))


def pair(hand_i, hand_j, view_i, view_j, layout):
    a = join(invert(hand_j), hand_i)
    if layout == "on":
        return a, join(view_j, invert(view_i))
    if layout == "off":
        return a, join(invert(view_j), view_i)
    raise ValueError("worksheet layout must be on or off")


def cube_rotations():
    for p, signs in product(permutations(range(3)), product((-1, 1), repeat=3)):
        swaps = sum(p[i] > p[j] for i in range(3) for j in range(i+1, 3))
        if (-1)**swaps*signs[0]*signs[1]*signs[2] == 1:
            yield tuple(tuple(signs[i] if j == k else 0 for j in range(3))
                        for i, k in enumerate(p))
