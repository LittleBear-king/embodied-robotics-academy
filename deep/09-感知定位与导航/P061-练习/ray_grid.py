"""Small synthetic cardinal-grid ray model, not a real scan driver."""
from collections import Counter
from dataclasses import dataclass
import sys
import unittest

W,H=8,5


@dataclass(frozen=True)
class Ray:
    source: tuple
    final: tuple
    kind: str  # hit, certified_clear, no_evidence


RAYS=(
    Ray((0,1),(4,1),"hit"),
    Ray((0,2),(4,2),"hit"),
    Ray((0,3),(4,3),"hit"),
    Ray((0,0),(6,0),"certified_clear"),
    Ray((0,4),(7,4),"no_evidence"),
    Ray((7,3),(4,3),"hit"),
)


def covered(r):
    x,y=r.source
    a,b=r.final
    if (r.kind not in ("hit","certified_clear","no_evidence")
        or (x,y)==(a,b) or not (x==a or y==b)
        or not (0<=x<W and 0<=a<W and 0<=y<H and 0<=b<H)):
        raise ValueError("invalid virtual ray")
    dx=(a>x)-(a<x)
    dy=(b>y)-(b<y)
    cells=[]
    while (x,y)!=(a,b):
        x+=dx
        y+=dy
        cells.append((x,y))
    return tuple(cells)


def mapping(rays, policy):
    if policy not in ("endpoints","ray"):
        raise ValueError("unknown policy")
    hit,free=Counter(),Counter()
    segments=[(r,covered(r)) for r in rays]
    for r,cells in segments:
        if r.kind=="hit":
            hit[cells[-1]]+=1
    if policy=="ray":
        for r,cells in segments:
            if r.kind=="no_evidence":
                continue
            for p in (cells[:-1] if r.kind=="hit" else cells):
                free[p]+=1
                if hit[p]:  # retain contradiction, do not clear farther
                    break
    answer={ (x,y):"occupied" if hit[x,y] else "free" if free[x,y] else "unknown"
             for y in range(H) for x in range(W)}
    conflicts={p for p in hit if free[p]}
    return answer,conflicts


class Tests(unittest.TestCase):
    def test_same_wall_and_fixed_denominator(self):
        end,_=mapping(RAYS,"endpoints")
        ray,_=mapping(RAYS,"ray")
        self.assertEqual(Counter(end.values()),{"occupied":3,"unknown":37})
        self.assertEqual(Counter(ray.values()),{"occupied":3,"free":17,"unknown":20})

    def test_beyond_wall_has_no_release(self):
        grid,_=mapping(RAYS,"ray")
        self.assertEqual([grid[5,1],grid[5,2],grid[5,3]],["unknown","unknown","free"])
        self.assertEqual([grid[x,4] for x in range(W)],["unknown"]*W)

    def test_endpoint_semantics(self):
        data,_=mapping(RAYS,"ray")
        self.assertEqual((data[4,1],data[3,1],data[6,0],data[7,0]),
                         ("occupied","free","free","unknown"))

    def test_conflict_is_logged_and_not_cleared(self):
        grid,k=mapping(RAYS+(Ray((0,1),(5,1),"certified_clear"),),"ray")
        self.assertEqual((grid[4,1],grid[5,1],k),("occupied","unknown",{(4,1)}))
        self.assertEqual(mapping(tuple(reversed(RAYS)),"ray"),mapping(RAYS,"ray"))

    def test_axis_contract(self):
        self.assertEqual(covered(Ray((3,3),(3,0),"hit")),((3,2),(3,1),(3,0)))
        with self.assertRaises(ValueError):
            covered(Ray((0,0),(1,1),"hit"))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        chars={"occupied":"#","free":".","unknown":"?"}
        for mode in ("endpoints","ray"):
            grid,conf=mapping(RAYS,mode)
            print(mode,dict(Counter(grid.values())),sorted(conf))
            for y in range(H):
                print("".join(chars[grid[x,y]] for x in range(W)))
    else:
        raise SystemExit("usage: ray_grid.py [--test]")
