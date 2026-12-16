"""Exact static worksheet checks for two paper-strip counts."""
from fractions import Fraction as Q
from itertools import combinations, product

ROWS = (("x-low", -1, 0, 0), ("y-low", 0, -1, 0),
        ("x-frame", 1, 0, 4), ("y-frame", 0, 1, 3),
        ("total", 1, 1, 5), ("ink", 2, 1, 8))


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def score(point):
    x, y = point
    return 3*x + 2*y


def directly_legal(point, ink=8):
    x, y = point
    return 0 <= x <= 4 and 0 <= y <= 3 and x+y <= 5 and 2*x+y <= ink


def largest_step(point, direction):
    x, y = point
    dx, dy = direction
    limits = []
    for name, a, b, cap in ROWS:
        spare = cap-a*x-b*y
        if spare < 0:
            raise ValueError("invalid initial paper allocation")
        use = a*dx+b*dy
        if use > 0:
            limits.append((Q(spare)/use, name))
    if not limits:
        return None, ()
    best = min(value for value, name in limits)
    return best, tuple(name for value, name in limits if value == best)


def corners(rows):
    result = set()
    for (_, a, b, m), (_, c, d, n) in combinations(rows, 2):
        det = a*d-b*c
        if det:
            point = Q(m*d-b*n, det), Q(a*n-c*m, det)
            if all(u*point[0]+v*point[1] <= cap for _, u, v, cap in rows):
                result.add(point)
    return result


def main():
    pts = corners(ROWS)
    require(pts == {(0,0), (4,0), (3,2), (2,3), (0,3)}, "paper corners")
    cap = ROWS[-1][-1] + ROWS[-2][-1]
    exact = max(map(score, pts))
    require(exact == cap == 13 and score((3,2)) == cap and directly_legal((3,2)),
            "upper bound certificate")
    scores = {(x,y): score((x,y)) for x, y in product(range(5), range(4))
              if directly_legal((x,y))}
    require(len(scores) == 16 and max(scores.values()) == 13, "integer cross-check")
    one = ROWS + (("y-fixed-high",0,1,1), ("y-fixed-low",0,-1,-1))
    slice_best = max(map(score, corners(one)))
    integer_slice = max(score((x,1)) for x in range(5) if directly_legal((x,1)))
    require(slice_best == Q(25,2) and integer_slice == 11, "slice grid gap")
    require(largest_step((4,0), (0,1)) == (0, ("ink",)), "zero step")
    require(largest_step((4,0), (-1,2)) == (1, ("total",)), "edge gain")
    require(largest_step((1,1), (1,2)) == (1, ("y-frame", "total")), "tied rows")
    require(largest_step((1,1), (0,0)) == (None, ()), "zero direction")
    try:
        largest_step((5,0), (0,1))
    except ValueError:
        pass
    else:
        raise RuntimeError("accepted invalid initial allocation")

    checks = 0
    steps = (0, Q(1,4), Q(1,2), 1, Q(5,4), 2)
    for x, y in scores:
        for dx, dy in product(range(-2,3), repeat=2):
            limit, keys = largest_step((x,y), (dx,dy))
            for t in steps:
                point = x+t*dx, y+t*dy
                require(directly_legal(point) == (limit is None or t <= limit),
                        ("ray", x, y, dx, dy, t))
                checks += 1
    for cap in (6,7,8,9,10):
        table = ROWS[:-1] + (("ink", 2, 1, cap),)
        expected = {6: Q(21,2), 7:12, 8:13, 9:14, 10:14}[cap]
        require(max(map(score, corners(table))) == expected, "allowance change")
    print("PAPER maximum=13 at=3,2 slice_continuous=25/2 slice_integer=11")
    print(f"PASS point_direction_step_checks={checks} budget_variants=5")


if __name__ == "__main__":
    main()
