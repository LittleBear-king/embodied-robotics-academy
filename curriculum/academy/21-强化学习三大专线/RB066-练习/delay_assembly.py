"""Integer synthetic lag-offset identifiability, no devices or external I/O."""
from dataclasses import dataclass, replace
from itertools import permutations, product
import json
import sys
import unittest


@dataclass(frozen=True)
class Witness:
    tick: int
    angle: int | None
    endpoint: str = "paper-axis-capture-v1"


RAMP = dict(enumerate((0,2,4,6,8,10,12,14)))
MIXED = dict(enumerate((0,0,0,2,4,6,6,6)))
GRID = tuple(product((-1,1),range(3),range(-3,8)))


def evaluate(reference, rows, required, grid=GRID):
    if len(set(required)) != len(required) or not required:
        raise ValueError("invalid evaluation plan")
    if any(t-lag not in reference for _,lag,_ in grid for t in required):
        raise ValueError("support must be common to all candidates")
    samples = {}
    for row in rows:
        if row.tick not in required or row.tick in samples:
            raise ValueError("unexpected or duplicate witness")
        if row.endpoint != "paper-axis-capture-v1":
            raise ValueError("wrong endpoint")
        samples[row.tick] = row.angle
    usable = {t:a for t,a in samples.items() if a is not None}
    matches = [(s,l,b) for s,l,b in grid
               if all(s*reference[t-l]+b == a for t,a in usable.items())]
    status = ("unknown-coverage" if len(usable) != len(required) else
              "unique-in-grid" if len(matches) == 1 else
              "ambiguous" if matches else "reject-grid")
    return {"candidates":matches,"status":status,"usable":len(usable),
            "missing":sorted(set(required)-usable.keys())}


def readings(ref,ticks,sign,lag,bias):
    return tuple(Witness(t,sign*ref[t-lag]+bias) for t in ticks)


R_T = (2,3,4,5)
M_T = (2,3,4,5,6,7)
R_ROWS = readings(RAMP,R_T,1,1,3)
M_ROWS = readings(MIXED,M_T,1,1,3)


class Tests(unittest.TestCase):
    def test_ramp(self):
        r=evaluate(RAMP,R_ROWS,R_T)
        self.assertEqual(r["status"],"ambiguous")
        self.assertEqual(r["candidates"],[(1,0,1),(1,1,3),(1,2,5)])

    def test_mixed(self):
        self.assertEqual(evaluate(MIXED,M_ROWS,M_T)["candidates"],[(1,1,3)])
        self.assertEqual(evaluate(MIXED,M_ROWS,M_T)["status"],"unique-in-grid")
        self.assertEqual(evaluate(MIXED,readings(MIXED,M_T,-1,2,3),M_T)["candidates"],[(-1,2,3)])

    def test_unknown(self):
        self.assertEqual(evaluate(MIXED,M_ROWS[:-1],M_T)["status"],"unknown-coverage")
        r=evaluate(MIXED,tuple(replace(x,angle=None) if x.tick==3 else x for x in M_ROWS),M_T)
        self.assertEqual((r["usable"],r["missing"]),(5,[3]))
        self.assertEqual(evaluate(MIXED,(),M_T)["status"],"unknown-coverage")

    def test_bad_evidence(self):
        for rows,ticks in ((M_ROWS+M_ROWS[:1],M_T),
                           (M_ROWS[:-1]+(Witness(8,9),),M_T),
                           (M_ROWS[:-1]+(replace(M_ROWS[-1],endpoint="delivery"),),M_T),
                           ((),(1,)), ((),()), ((),(2,2))):
            with self.assertRaises(ValueError):
                evaluate(MIXED,rows,ticks)
        self.assertEqual(evaluate(MIXED,M_ROWS[:-1]+(Witness(7,99),),M_T)["status"],"reject-grid")

    def test_permutations(self):
        for rows in permutations(R_ROWS):
            self.assertEqual(evaluate(RAMP,rows,R_T),evaluate(RAMP,R_ROWS,R_T))

    def test_contrast_oracle(self):
        for ref,ticks in ((RAMP,R_T),(MIXED,M_T)):
            start=ticks[0]
            for s,l,b in GRID:
                rows=readings(ref,ticks,s,l,b)
                y={w.tick:w.angle for w in rows}
                expected=[]
                for sign,lag in product((-1,1),range(3)):
                    bias=y[start]-sign*ref[start-lag]
                    if -3 <= bias <= 7 and tuple(y[t]-y[start] for t in ticks)==tuple(
                            sign*(ref[t-lag]-ref[start-lag]) for t in ticks):
                        expected.append((sign,lag,bias))
                self.assertEqual(evaluate(ref,rows,ticks)["candidates"],expected)


if __name__ == "__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-delay-assembly-v1","units":{"tick_ms":10,"angle":"degree"},
                          "ramp":evaluate(RAMP,R_ROWS,R_T),"mixed":evaluate(MIXED,M_ROWS,M_T),
                          "missing":evaluate(MIXED,M_ROWS[:-1],M_T)},sort_keys=True))
    else:
        unittest.main()
