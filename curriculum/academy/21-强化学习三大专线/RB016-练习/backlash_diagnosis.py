from dataclasses import dataclass, replace
from itertools import product
import sys
import unittest

@dataclass(frozen=True)
class Row:
    tick: int
    x: int
    y: int | None
    version: str = "play-paper-v1"
    epoch: int = 2
    unit: str = "mrad"
    time_unit: str = "ms"
    frame: str = "aligned-positive"
    inlet: str = "paper-input"
    outlet: str = "paper-output"

def play(xs, width):
    if type(width) is not int or width < 0:
        raise ValueError("width must be a nonnegative integer half-width")
    y = 0
    out = []
    for x in xs:
        y = min(x + width, max(x - width, y))
        out.append(y)
    return tuple(out)

def lag(xs):
    return (0,) + tuple(xs[:-1])

def fit(rows):
    ts = tuple(r.tick for r in rows)
    if (not rows or any(type(t) is not int or t < 0 for t in ts)
            or ts[0] != 0 or any(b <= a for a,b in zip(ts,ts[1:]))
            or any(r.version != "play-paper-v1" or type(r.epoch) is not int
                   or r.epoch != 2 or r.unit != "mrad" or r.time_unit != "ms"
                   or r.frame != "aligned-positive" or r.inlet != "paper-input"
                   or r.outlet != "paper-output" or type(r.x) is not int
                   or (r.y is not None and type(r.y) is not int) for r in rows)):
        return "INVALID", (), 0
    xs = tuple(r.x for r in rows)
    models = {f"play-{h}": play(xs,h) for h in (1,2,3)}
    models["lag-row-1"] = lag(xs)
    known = sum(r.y is not None for r in rows)
    matches = tuple(k for k, ys in models.items()
                    if all(r.y is None or r.y == p for r,p in zip(rows,ys)))
    tag = ("NO_MATCH" if not matches else "AMBIGUOUS" if len(matches)>1
           else "PARTIAL_UNIQUE" if known<len(rows) else "UNIQUE_IN_SET")
    return tag, matches, known

def frame(xs, ys, tick_step=10):
    return tuple(Row(i*tick_step,x,y) for i,(x,y) in enumerate(zip(xs,ys)))

def reverse_witness(rows, start, moved):
    if fit(rows)[0] == "INVALID":
        return "INVALID", None
    d = {r.tick:r for r in rows}
    if start not in d or moved not in d or moved <= start:
        return "UNKNOWN", None
    relevant = [r for r in rows if start<=r.tick<=moved]
    y = relevant[0].y
    if len(relevant)<3 or y is None or any(r.y is None for r in relevant):
        return "UNKNOWN", None
    if (any(a.x<=b.x for a,b in zip(relevant,relevant[1:]))
            or any(r.y!=y for r in relevant[:-1]) or relevant[-1].y>=y):
        return "NOT_WITNESS", None
    return "SAMPLED_BRACKET", (relevant[0].x-relevant[-2].x,
                               relevant[0].x-relevant[-1].x)

X_RAMP = (0,2,4,6)
Y_RAMP = (0,0,2,4)
X_REV = (0,2,4,6,5,4,3,2,1,0)
Y_REV = (0,0,2,4,4,4,4,4,3,2)

class Checks(unittest.TestCase):
    def test_equal_prefix(self):
        self.assertEqual(play(X_RAMP,2), Y_RAMP)
        self.assertEqual(lag(X_RAMP), Y_RAMP)
        self.assertEqual(fit(frame(X_RAMP,Y_RAMP)), ("AMBIGUOUS", ("play-2","lag-row-1"),4))

    def test_reverse_and_bracket(self):
        self.assertEqual(play(X_REV,2), Y_REV)
        rows = frame(X_REV,Y_REV)
        self.assertEqual(fit(rows), ("UNIQUE_IN_SET", ("play-2",),10))
        self.assertEqual(reverse_witness(rows,30,80), ("SAMPLED_BRACKET",(4,5)))
        self.assertEqual(fit(frame(X_REV,lag(X_REV))), ("UNIQUE_IN_SET",("lag-row-1",),10))

    def test_missing(self):
        rows = frame(X_REV, Y_REV)
        no_tail = tuple(replace(r,y=None) if r.tick>=40 else r for r in rows)
        self.assertEqual(fit(no_tail), ("AMBIGUOUS",("play-2","lag-row-1"),4))
        partial = rows[:-1]+(replace(rows[-1],y=None),)
        self.assertEqual(fit(partial), ("PARTIAL_UNIQUE",("play-2",),9))
        self.assertEqual(reverse_witness(tuple(replace(r,y=None) if r.tick==60 else r for r in rows),30,80), ("UNKNOWN",None))

    def test_contract(self):
        rows = frame(X_RAMP,Y_RAMP)
        for kw in (dict(version="old"),dict(unit="rad"),dict(time_unit="s"),
                   dict(epoch=1),dict(frame="mirror"),dict(outlet="echo"),
                   dict(tick=0),dict(y=True)):
            self.assertEqual(fit(rows[:1]+(replace(rows[1],**kw),)+rows[2:])[0],"INVALID")
        self.assertEqual(fit(rows[:1]+(replace(rows[1],y=9),)+rows[2:])[0],"NO_MATCH")

    def test_zero_width_and_timing(self):
        self.assertEqual(play(X_REV,0), X_REV)
        self.assertEqual(fit(frame(X_RAMP,Y_RAMP,5))[1], ("play-2","lag-row-1"))
        self.assertEqual(fit(frame(X_RAMP,Y_RAMP,20))[1], ("play-2","lag-row-1"))

    def test_grid(self):
        count = 0
        for xs in product(range(-2,3), repeat=4):
            for h in (0,1,2,3):
                got = play(xs,h)
                y = 0
                expected = []
                for x in xs:
                    y = min(range(x-h,x+h+1), key=lambda k: abs(k-y))
                    expected.append(y)
                self.assertEqual(got,tuple(expected))
                count += 1
        self.assertEqual(count,2500)

def report():
    print("play-paper-v1; mrad; ms; aligned-positive; epoch=2; hardware=UNVERIFIED")
    for label, xs, ys in (
        ("ramp",X_RAMP,Y_RAMP), ("reverse",X_REV,Y_REV),
        ("lag-control",X_REV,lag(X_REV)),
        ("reverse-hidden",X_REV,Y_RAMP+(None,)*6),
        ("one-missing",X_REV,Y_REV[:-1]+(None,)),
    ):
        rows = frame(xs,ys)
        print(label,fit(rows),reverse_witness(rows,30,80))
    print("grid=2500; bracket=sampled-displacement-pair; lag=row-not-physical-time")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
