from fractions import Fraction as F
from itertools import product


def step(rows, grid, before, target, band, dwell):
    if not grid or dwell < 1 or band < 0 or target == before:
        raise ValueError('invalid contract')
    if tuple(grid) != tuple(sorted(set(grid))):
        raise ValueError('invalid grid')
    by_tick = dict(rows)
    if len(by_tick) != len(rows) or set(by_tick)-set(grid):
        raise ValueError('duplicate or out-of-scope sample')
    if set(by_tick) != set(grid):
        return None, 'unknown'
    sign = 1 if target > before else -1
    overshoot = F(max(0,*(sign*(y-target) for y in by_tick.values())),
                  abs(target-before))
    extent = len(grid)
    while extent > 0 and abs(by_tick[grid[extent-1]]-target) <= band:
        extent -= 1
    settling = grid[extent] if len(grid)-extent >= dwell else 'unproven'
    return overshoot, settling


def gap(up, down, levels):
    if set(up) != set(levels) or set(down) != set(levels):
        return None
    return {level:down[level]-up[level] for level in levels}


def check(actual, expected):
    if actual != expected:
        raise AssertionError((actual,expected))


if __name__ == '__main__':
    clock = tuple(range(6))
    check(step(list(enumerate([0,9,12,10,9,10])),clock,0,10,1,2),(F(1,5),3))
    check(step(list(enumerate([10,1,-2,0,1,0])),clock,10,0,1,2),(F(1,5),3))
    check(step(list(enumerate([0,10,12,10,12,10])),clock,0,10,1,2),(F(1,5),'unproven'))
    check(step([(0,0),(5,10)],clock,0,10,1,2),(None,'unknown'))
    check(step([(0,0),(1,12)],(0,1),0,10,0,1),(F(1,5),'unproven'))
    check(gap({0:1,1:4,2:7},{0:1,1:6,2:7},(0,1,2)),{0:0,1:2,2:0})
    check(gap({0:1,1:4},{0:1,1:6,2:7},(0,1,2)),None)
    try:
        step([(0,0),(0,1)],clock,0,10,1,2)
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate accepted')
    count = 0
    for values in product((8,9,10,11,12),repeat=5):
        for d in (1,2,3):
            grid = tuple(range(5))
            candidates = [i for i in grid if 5-i >= d
                          and all(9<=values[j]<=11 for j in range(i,5))]
            score = F(max([0]+[y-10 for y in values]),10)
            check(step(list(enumerate(values)),grid,0,10,1,d),
                  (score,min(candidates) if candidates else 'unproven'))
            count += 1
    print('fixed cases passed; independent suffix checks:', count)
