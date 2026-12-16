"""WM041: synthetic exhibit-card grids. No sensors, geometry files, or hardware."""
from fractions import Fraction as F
from itertools import product

U, FREE, BOX = "?", ".", "#"


def check(condition, clue):
    if not condition:
        raise RuntimeError(clue)


def shifted_evidence(board, source, offsets):
    # The source contains only explicit observations. Unknown has no constraint.
    for dx in sorted(set(offsets)):
        facts = {(x + dx, y): s for (x, y), s in source.items() if s != U}
        if facts.keys() <= board:
            yield dx, facts


def analytical(board, source, offsets, region):
    results, possible = [], set()
    for dx, facts in shifted_evidence(board, source, offsets):
        tags = count_tags(facts.get(cell, U) for cell in region)
        low, high = tags[BOX], tags[BOX] + tags[U]
        results.append((dx, low, high, len(region) - tags[U]))
        possible.update(range(low, high + 1))
    return tuple(results), frozenset(possible)


def count_tags(tags):
    counts = {U: 0, FREE: 0, BOX: 0}
    for tag in tags:
        counts[tag] += 1
    return counts


def exhaustive(board, source, offsets, region):
    # Generate target worlds first. Then match source evidence for each offset.
    # No shifted-evidence helper is shared with the analytical path.
    cells = sorted(board)
    costs = {dx: set() for dx in offsets}
    known = {dx: 0 for dx in offsets}
    for marks in product((FREE, BOX), repeat=len(cells)):
        paper = dict(zip(cells, marks))
        for dx in costs:
            if all(mark == U or paper.get((sx + dx, sy)) == mark
                   for (sx, sy), mark in source.items()):
                costs[dx].add(sum(paper[c] == BOX for c in region))
                known[dx] = sum(source.get((x - dx, y), U) != U for x, y in region)
    results = [(dx, min(values), max(values), known[dx])
               for dx, values in sorted(costs.items()) if values]
    return tuple(results), frozenset().union(*costs.values())


def query(result, n, min_cover, threshold, max_width):
    if n == 0:
        raise ValueError("empty query region")
    rows, possible = result
    if not rows or not possible:
        return "invalid-registration", None, None
    coverage = min(F(row[3], n) for row in rows)
    bounds = min(possible), max(possible)
    if coverage < min_cover:
        return "coverage-deficit", coverage, bounds
    if bounds[1] - bounds[0] > max_width:
        return "tolerance-deficit", coverage, bounds
    if bounds[0] >= threshold:
        return "yes", coverage, bounds
    if bounds[1] < threshold:
        return "no", coverage, bounds
    return "unknown", coverage, bounds


def grid(w, h):
    return {(x, y) for x in range(w) for y in range(h)}


def main():
    board = grid(7, 2)
    source = {(2, 0): FREE, (3, 0): BOX, (4, 0): FREE}
    poses = (-1, 0, 1)
    corridor = frozenset((x, 0) for x in (2, 3, 4))
    center = frozenset({(3, 0)})
    side = frozenset({(3, 1)})
    results = {}
    for name, cells in (("corridor", corridor), ("center", center), ("other-row", side)):
        a = analytical(board, source, poses, cells)
        b = exhaustive(board, source, poses, cells)
        check(a == b, name)
        results[name] = a
    corridor_ans = query(results["corridor"], 3, F(2, 3), 1, 1)
    center_ans = query(results["center"], 1, F(1), 1, 1)
    side_ans = query(results["other-row"], 1, F(1), 1, 1)
    check(corridor_ans == ("yes", F(2, 3), (1, 2)), "corridor certificate")
    check(center_ans == ("unknown", F(1), (0, 1)), "fully covered center not identifiable")
    check(side_ans == ("coverage-deficit", F(0), (0, 1)), "unknown is not free")
    tight = query(analytical(board, source, (0,), center), 1, F(1), 1, 0)
    check(tight == ("yes", F(1), (1, 1)), "independent offset witness")
    rejected = query(analytical(board, source, (9,), center), 1, F(1), 1, 1)
    check(rejected == ("invalid-registration", None, None), "no feasible offset")
    gap_source = {(x, 0): BOX if x % 2 else FREE for x in range(1, 6)}
    gap_region = frozenset({(2, 0), (4, 0)})
    gap = analytical(grid(7, 1), gap_source, poses, gap_region)
    check(gap == exhaustive(grid(7, 1), gap_source, poses, gap_region), "gap dual track")
    check(gap[1] == frozenset({0, 2}), "hull includes impossible count")
    # Deliberately incorrect fill of an unobserved point; expose false certainty.
    zero_filled_side = dict(source)
    zero_filled_side[(3, 1)] = FREE
    check(query(analytical(board, zero_filled_side, (0,), side), 1, F(1), 1, 1)
          == ("no", F(1), (0, 0)), "imputation creates an unwarranted certificate")
    counter = 0
    small = grid(5, 1)
    subsets = tuple(frozenset((x, 0) for x in range(5) if mask & 1 << x)
                    for mask in range(1, 32))
    for marks, region, choice in product(product((U, FREE, BOX), repeat=3), subsets,
                                          ((-1,), (0,), (1,), (-1, 0, 1), (9,))):
        obs = dict(zip(((1, 0), (2, 0), (3, 0)), marks))
        a, b = analytical(small, obs, choice, region), exhaustive(small, obs, choice, region)
        check(a == b, (marks, region, choice))
        counter += 1
    print("paper query A / B / lower row:", corridor_ans, center_ans, side_ans)
    print("center with independent offset constraint:", tight)
    print("non-interval feasible count set:", sorted(gap[1]))
    print("small exhaustive cases:", counter)


if __name__ == "__main__":
    main()
