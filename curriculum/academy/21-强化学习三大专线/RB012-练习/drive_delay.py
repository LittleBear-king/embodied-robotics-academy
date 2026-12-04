from dataclasses import dataclass, replace
import sys
import unittest

EVENTS = ("request", "dispatch", "receipt", "effect", "report")
BUDGET = 10

@dataclass(frozen=True)
class Event:
    kind: str
    stamp: int
    version: str = "delay-paper-v1"
    epoch: int = 2
    seq: int = 17
    axis: str = "paper-A"
    clock: str = "virtual-A"
    unit: str = "ms"
    origin: str = ""

def make(points=(0, 2, 4, 9, 15)):
    return tuple(Event(k, t, origin=k + "-fixture")
                 for k, t in zip(EVENTS, points))

def evaluate(rows, cutoff=20):
    unique = {}
    quarantine = 0
    for e in rows:
        if (e.kind not in EVENTS or e.origin != e.kind + "-fixture"
                or e.version != "delay-paper-v1" or e.axis != "paper-A"
                or type(e.epoch) is not int or e.epoch != 2
                or type(e.seq) is not int or e.seq != 17
                or e.clock != "virtual-A" or e.unit != "ms"
                or type(e.stamp) is not int or e.stamp < 0):
            quarantine += 1
        elif e.stamp <= cutoff:
            unique.setdefault(e.kind, []).append(e.stamp)
    points = {k: v[0] for k, v in unique.items() if len(v) == 1}
    pairs = (("request", "dispatch"), ("dispatch", "receipt"),
             ("receipt", "effect"), ("effect", "report"),
             ("request", "effect"), ("request", "report"))
    if any(b < a for a, b in zip(
            [points[k] for k in EVENTS if k in points],
            [points[k] for k in EVENTS if k in points][1:])):
        return "ORDER_CONFLICT", (None,) * len(pairs), quarantine
    elapsed = tuple(points[b] - points[a] if a in points and b in points else None
                    for a, b in pairs)
    if any(len(v) > 1 for v in unique.values()):
        outcome = "AMBIGUOUS"
    elif elapsed[4] is None:
        outcome = "EFFECT_UNKNOWN"
    else:
        outcome = "WITHIN" if elapsed[4] <= BUDGET else "LATE"
    return outcome, elapsed, quarantine

class Checks(unittest.TestCase):
    def test_split(self):
        self.assertEqual(evaluate(make()), ("WITHIN", (2, 2, 5, 6, 9, 15), 0))
        self.assertEqual(evaluate(make((0, 6, 8, 9, 15)))[1], (6, 2, 1, 6, 9, 15))

    def test_ack_is_not_effect(self):
        a = evaluate(make((0, 2, 4, 9, 15)))
        b = evaluate(make((0, 2, 4, 12, 15)))
        self.assertEqual((a[0], b[0]), ("WITHIN", "LATE"))
        self.assertEqual((a[1][:2], a[1][-1]), (b[1][:2], b[1][-1]))

    def test_cutoff(self):
        self.assertEqual(evaluate(make(), 8)[0], "EFFECT_UNKNOWN")
        self.assertEqual(evaluate(make(), 9), ("WITHIN", (2, 2, 5, None, 9, None), 0))
        self.assertEqual(evaluate(make((0, 2, 4, 10, 15)))[0], "WITHIN")
        self.assertEqual(evaluate(make((0, 2, 4, 11, 15)))[0], "LATE")

    def test_semantics(self):
        rows = make()
        for changes in (dict(clock="other"), dict(origin="receipt-fixture"),
                        dict(unit="us"), dict(epoch=1), dict(seq=18),
                        dict(axis="paper-B"), dict(version="delay-paper-v0"),
                        dict(stamp=True)):
            r = evaluate(rows[:3] + (replace(rows[3], **changes), rows[4]))
            self.assertEqual((r[0], r[1][4], r[1][5], r[2]),
                             ("EFFECT_UNKNOWN", None, 15, 1))

    def test_conflicts(self):
        rows = make()
        self.assertEqual(evaluate(rows[::-1]), evaluate(rows))
        self.assertEqual(evaluate(rows + (rows[3],))[0], "AMBIGUOUS")
        self.assertEqual(evaluate(rows + (replace(rows[3], stamp=10),))[0], "AMBIGUOUS")
        self.assertEqual(evaluate(make((0, 2, 8, 7, 15)))[0], "ORDER_CONFLICT")
        self.assertEqual(evaluate(make((0, 0, 0, 0, 0)))[1], (0,) * 6)

    def test_grid(self):
        import itertools
        count = 0
        for gaps in itertools.product(range(5), repeat=4):
            points = (3,) + tuple(3 + sum(gaps[:i]) for i in range(1, 5))
            outcome, values, rejected = evaluate(make(points))
            self.assertEqual(values, gaps + (sum(gaps[:3]), sum(gaps)))
            self.assertEqual(outcome, ("WITHIN", "LATE")[sum(gaps[:3]) > 10])
            self.assertEqual(rejected, 0)
            count += 1
        self.assertEqual(count, 625)

def report():
    print("delay-paper-v1 virtual-A ms epoch=2 seq=17 axis=paper-A physical=UNVERIFIED")
    print("columns=queue,dispatch-receipt,receipt-effect,effect-report,request-effect,request-report")
    for name, rows, end in (
        ("baseline", make(), 20),
        ("queue-redistributed", make((0, 6, 8, 9, 15)), 20),
        ("same-receipt-late-effect", make((0, 2, 4, 12, 15)), 20),
        ("cut-before-effect", make(), 8),
        ("cut-at-effect", make(), 9),
        ("foreign-clock", make()[:3] + (replace(make()[3], clock="other"), make()[4]), 20),
        ("order-conflict", make((0, 2, 8, 7, 15)), 20),
    ):
        print(name, end, *evaluate(rows, end))
    print("grid=625 threshold=10 closed")

if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        report()
    else:
        unittest.main()
