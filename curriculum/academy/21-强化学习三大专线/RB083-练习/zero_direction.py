"""Paper-only zero and direction witness checks; no I/O to devices."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product

@dataclass(frozen=True)
class Contract:
    joint: str = 'paper_left_knee'
    member: str = 'paper-link-L'
    frame: str = 'paper-parent'
    clock: str = 'paper-time-v1'
    epoch: str = 'assembly-v2'
    calibration: str = 'cal-v3'
    code: str = 'count-v1'
    angle: str = 'deg-v1'
    modulus: int = 1024
    zero: int = 1010
    scale: F = F(1, 4)
    direction: int = -1

@dataclass(frozen=True)
class Row:
    t: int
    raw: int
    low: F
    high: F
    joint: str = 'paper_left_knee'
    member: str = 'paper-link-L'
    frame: str = 'paper-parent'
    clock: str = 'paper-time-v1'
    epoch: str = 'assembly-v2'
    calibration: str = 'cal-v3'
    code: str = 'count-v1'
    angle: str = 'deg-v1'

FIELDS = ('joint', 'member', 'frame', 'clock', 'epoch', 'calibration', 'code', 'angle')
C = Contract()
ROWS = (Row(10, 1010, F(-1, 2), F(1, 2)),
        Row(20, 2, F(-9, 2), F(-7, 2)),
        Row(30, 994, F(7, 2), F(9, 2)))

def delta(raw, origin, m):
    residue = (raw - origin) % m
    if 2 * residue == m:
        return None
    return residue - m if 2 * residue > m else residue

def check(c, rows):
    if (c.modulus < 2 or not 0 <= c.zero < c.modulus or c.scale <= 0
        or c.direction not in (-1, 1) or (c.code, c.angle) != ('count-v1', 'deg-v1')):
        return 'contract-invalid', ()
    if (not all(all(getattr(c, f) == getattr(r, f) for f in FIELDS)
            and 0 <= r.raw < c.modulus and r.low <= r.high for r in rows)
            or any(a.t >= b.t for a, b in zip(rows, rows[1:]))):
        return 'row-invalid', ()
    pairs = []
    for r in rows:
        d = delta(r.raw, c.zero, c.modulus)
        if d is None:
            return 'branch-unknown', ()
        q = c.direction * c.scale * d
        if not r.low <= q <= r.high:
            return 'witness-conflict', ()
        pairs.append((d, q))
    anchor = any(r.raw == c.zero and r.low <= 0 <= r.high for r in rows)
    positive = any(r.low > 0 for r in rows)
    negative = any(r.high < 0 for r in rows)
    return ('paper-supported' if anchor and positive and negative else 'coverage-unknown',
            tuple(pairs))

def report():
    scenarios = {
        'declared': check(C, ROWS),
        'direction-reversed': check(replace(C, direction=1), ROWS),
        'anchor-shifted': check(replace(C, zero=1014), ROWS),
        'only-anchor': check(C, ROWS[:1]),
        'only-anchor-and-one-side': check(C, ROWS[:2]),
        'old-assembly': check(C, (ROWS[0], replace(ROWS[1], epoch='assembly-v1'), ROWS[2])),
        'half-turn': check(C, (Row(40, 498, F(-200), F(200)),)),
    }
    return {'synthetic': True, 'device_validated': False, 'scenarios': scenarios}

class Tests(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(check(C, ROWS), ('paper-supported', ((0,0),(16,-4),(-16,4))))
    def test_perturbations(self):
        for c in (replace(C, direction=1), replace(C, zero=1014), replace(C, scale=F(1, 2))):
            self.assertEqual(check(c, ROWS)[0], 'witness-conflict')
        for c in (replace(C, scale=F(0)), replace(C, direction=0), replace(C, zero=1024)):
            self.assertEqual(check(c, ROWS)[0], 'contract-invalid')
    def test_coverage(self):
        for rows in ((), ROWS[:1], ROWS[:2], ROWS[1:]):
            self.assertEqual(check(C, rows)[0], 'coverage-unknown')
        self.assertEqual(check(C, (Row(10, 498, F(-200), F(200)),))[0], 'branch-unknown')
    def test_row_bindings(self):
        for field in FIELDS:
            self.assertEqual(check(C, (replace(ROWS[0], **{field: 'wrong'}),))[0], 'row-invalid')
        self.assertEqual(check(C, ROWS[::-1])[0], 'row-invalid')
        self.assertEqual(check(C, (ROWS[0], ROWS[0]))[0], 'row-invalid')
        self.assertEqual(check(C, (replace(ROWS[0], low=F(5)),))[0], 'row-invalid')
    def test_independent_modular_grid(self):
        n = 0
        for m in range(2,19):
            for raw, origin in product(range(m), repeat=2):
                routes = [raw-origin+k*m for k in (-1,0,1)]
                nearest = [d for d in routes if abs(d) == min(map(abs, routes))]
                self.assertEqual(delta(raw,origin,m), nearest[0] if len(nearest)==1 else None)
                n += 1
        self.assertEqual(n, 2108)
    def test_report_boundary(self):
        self.assertFalse(report()['device_validated'])
        self.assertTrue(report()['synthetic'])

if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'report':
        print(json.dumps(report(), default=str, sort_keys=True))
    else:
        unittest.main()
