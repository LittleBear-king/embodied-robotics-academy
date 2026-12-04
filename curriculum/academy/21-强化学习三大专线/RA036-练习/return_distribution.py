"""Exact artificial return PMFs and uniform categorical projection."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def pmf(rows):
    out = {}
    for x,p in rows:
        if p < 0:
            raise ValueError("negative mass")
        if p:
            out[F(x)] = out.get(F(x),F(0))+p
    if sum(out.values()) != 1:
        raise ValueError("invalid total mass")
    return out


def moments(d):
    m = sum((x*p for x,p in d.items()),F(0))
    return m,sum(((x-m)**2*p for x,p in d.items()),F(0))


def push(branches, gamma):
    rows = []
    for event_p,reward,terminal,tail in branches:
        if terminal:
            rows.append((reward,event_p))
        else:
            rows.extend((reward+gamma*x,event_p*p) for x,p in pmf(tail).items())
    return pmf(rows)


def project(rows, grid):
    mass = dict.fromkeys(grid,F(0))
    for x,p in pmf(rows).items():
        x = max(grid[0],min(grid[-1],x))
        if x in mass:
            mass[x] += p
        else:
            for l,u in zip(grid,grid[1:]):
                if l < x < u:
                    mass[l] += p*(u-x)/(u-l)
                    mass[u] += p*(x-l)/(u-l)
                    break
    return tuple(mass.values())


def tents(rows, grid):
    h = grid[1]-grid[0]
    total = []
    for y in grid:
        mass = F(0)
        for x,p in rows:
            clipped = max(grid[0],min(grid[-1],x))
            mass += max(F(0),1-abs(y-clipped)/h)*p
        total.append(mass)
    return tuple(total)


def exhaustive():
    n = 0
    for x,y,p,grid in product((F(i,2) for i in range(-4,13)),
                              (F(i,2) for i in range(-4,13)),
                              (F(0),F(1,4),F(1,2),F(3,4),F(1)),
                              ((0,2,4),(-2,0,2,4,6),(-1,0,1,2))):
        rows = ((x,p),(y,1-p))
        mass = project(rows,grid)
        want_m = sum((max(grid[0],min(grid[-1],a))*b for a,b in rows),F(0))
        if mass != tents(rows,grid) or sum(mass) != 1 or sum(g*m for g,m in zip(grid,mass)) != want_m:
            raise ValueError((rows,grid,mass))
        n += 1
    return n


def ordered(d):
    return [(str(k),str(p)) for k,p in sorted(d.items())]


def report():
    a = pmf(((2,F(1)),))
    b = pmf(((-2,F(1,2)),(6,F(1,2))))
    good = push(((F(1,2),0,False,((4,F(1)),)),
                 (F(1,2),2,False,((0,F(1)),))),F(1,2))
    wrong = pmf(((0,F(1,4)),(2,F(1,2)),(4,F(1,4))))
    src = ((-3,F(1,2)),(1,F(1,4)),(9,F(1,4)))
    clipped = project(src,(0,2,4))
    return {"same_mean": [moments(a),moments(b)],
            "negative_mass": [sum(p for x,p in a.items() if x<0),
                              sum(p for x,p in b.items() if x<0)],
            "joint":ordered(good),"independent_marginal_mutant":ordered(wrong),
            "projection":clipped,"mean_original_projected":
                [moments(pmf(src))[0],sum(x*p for x,p in zip((0,2,4),clipped))],
            "oracle_comparisons":exhaustive()}


class Tests(unittest.TestCase):
    def test_same_mean(self):
        self.assertEqual(report()["same_mean"],[(2,0),(2,16)])

    def test_joint(self):
        r = report()
        self.assertEqual(r["joint"],[("2","1")])
        self.assertEqual(r["independent_marginal_mutant"],
                         [("0","1/4"),("2","1/2"),("4","1/4")])

    def test_terminal(self):
        self.assertEqual(push(((F(1),3,True,((999,F(1)),)),),F(1,2)),{F(3):F(1)})

    def test_project(self):
        r = report()
        self.assertEqual(r["projection"],(F(5,8),F(1,8),F(1,4)))
        self.assertEqual(r["mean_original_projected"],[1,F(5,4)])
        self.assertEqual(project(((3,F(1)),),(0,2,4)),(0,F(1,2),F(1,2)))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            pmf(((1,F(1,2)),))

    def test_oracle(self):
        self.assertEqual(exhaustive(),4335)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
