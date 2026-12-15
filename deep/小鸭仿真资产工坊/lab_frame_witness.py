#!/usr/bin/env python3
"""Synthetic frame acceptance in millimetres; no CAD, simulator or robot accessed."""

from math import cos, dist, radians, sin
import json


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y * w - z * v, z * u - x * w, x * v - y * u)


def proper_rotation(matrix):
    rows_orthonormal = all(abs(dot(a, b) - int(i == j)) < 1e-12
                           for i, a in enumerate(matrix)
                           for j, b in enumerate(matrix))
    return rows_orthonormal and abs(dot(matrix[0], cross(matrix[1], matrix[2])) - 1) < 1e-12


def point_world(rotation, translation, pivot, axis, marker, angle):
    # Both pivot and axis are expressed in the zero-angle local frame.
    # Rodrigues' formula assumes axis is a unit vector.
    if not proper_rotation(rotation) or not abs(dot(axis, axis) - 1) < 1e-12:
        raise ValueError("expected a proper rotation and a unit axis")
    c, s = cos(angle), sin(angle)
    transverse = cross(axis, marker)
    longitudinal = dot(axis, marker) * (1 - c)
    local = tuple(p + r * c + t * s + a * longitudinal
                  for p, r, t, a in zip(pivot, marker, transverse, axis))
    return tuple(offset + dot(row, local) for offset, row in zip(translation, rotation))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    rotation = ((0, -1, 0), (1, 0, 0), (0, 0, 1))
    translation, pivot = (20, 30, 0), (10, 0, 0)
    axis, wrong_axis = (1, 0, 0), (0, 1, 0)
    marker = (0, 0, -40)
    angles = (-10, 0, 10)

    def witness(angle, a=axis, mark=marker):
        return point_world(rotation, translation, pivot, a, mark, radians(angle))

    expected = ((26.945927, 40, -39.392310),
                (20, 40, -40),
                (13.054073, 40, -39.392310))
    points = [witness(angle) for angle in angles]
    require(all(dist(p, ref) < 1e-6 for p, ref in zip(points, expected)),
            "three independent coordinate targets")
    wrong = witness(10, wrong_axis)
    require(dist(wrong, (20, 33.054073, -39.392310)) < 1e-6,
            "world axis incorrectly copied to local")
    error = dist(wrong, points[-1])
    require(9.82 < error < 9.83, "wrong-axis error is visible at +10 degrees")
    require(dist(witness(0, wrong_axis), points[1]) < 1e-10, "zero hides wrong axis")
    require(dist(witness(0, mark=(15, 0, 0)), witness(10, mark=(15, 0, 0))) < 1e-10,
            "on-axis point is blind to its own hinge")
    require(proper_rotation(rotation), "orthogonal right-handed frame")
    require(not proper_rotation(((-1, 0, 0), (0, 1, 0), (0, 0, 1))),
            "orthogonal mirror is rejected")
    require(not proper_rotation(((2, 0, 0), (0, 1, 0), (0, 0, 1))),
            "scale matrix is not rotation")
    world_pivot = (20, 40, 0)
    require(all(abs(dist(p, world_pivot) - 40) < 1e-9 for p in points),
            "distance to pivot is invariant")
    require(abs(points[0][0] + points[2][0] - 40) < 1e-9
            and abs(points[0][2] - points[2][2]) < 1e-9,
            "opposite angles mirror about fixture centre plane")
    metres = [tuple(x / 1000 for x in p) for p in points]
    metres_pivot = tuple(x / 1000 for x in world_pivot)
    gap_m = dist(metres[1], metres_pivot)
    wrong_gap_m = dist(points[1], world_pivot)  # Raw millimetres mislabeled as metres.
    require(abs(gap_m - 0.04) < 1e-12 and abs(wrong_gap_m - 0.04) > 1,
            "units negative control is rejected against forty millimetres")
    print(json.dumps({
        "case": "synthetic_frame_witness",
        "points_mm": [tuple(round(x, 6) for x in p) for p in points],
        "wrong_axis_plus_10_mm": tuple(round(x, 6) for x in wrong),
        "axis_copy_error_mm": round(error, 6),
        "checks": 11,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
