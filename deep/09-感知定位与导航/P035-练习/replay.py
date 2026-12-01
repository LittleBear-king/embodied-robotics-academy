"""Synthetic scalar filter: causal publish trace vs retrospective replay."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest

TICKS = 6
R = F(1)
TRUTH = (0, 0, 2, 2, 2, 2)


@dataclass(frozen=True)
class Packet:
    name: str
    stamp: int
    arrived: int
    z: F


@dataclass(frozen=True)
class Row:
    stream: str
    tick: int
    estimate: F
    variance: F
    innovation: F | None
    nis: F | None
    update: str | None
    rejected: tuple[str, ...]


def traces(packets, q=F(1), *, replay=False):
    if q < 0:
        raise ValueError("Q must be nonnegative")
    if any(not 0 <= item.stamp <= item.arrived < TICKS for item in packets):
        raise ValueError("out-of-scope event timeline")
    name = "RETROSPECTIVE" if replay else "ONLINE"
    rows, p, x = [], F(1), F(0)
    for tick in range(TICKS):
        if tick:
            p += q
        observed = sorted((a for a in packets if (a.stamp if replay else a.arrived) == tick),
                          key=lambda a: a.name)
        current = [a for a in observed if a.stamp == tick]
        if len(current) > 1:
            raise ValueError("fixture expects one fresh measurement per tick")
        rejected = tuple(a.name for a in observed if a.stamp != tick)
        innovation = nis = update = None
        if current:
            pkt = current[0]
            innovation = pkt.z - x
            s = p + R
            nis = innovation**2/s
            x += p/s*innovation
            p *= R/s
            update = pkt.name
        rows.append(Row(name,tick,x,p,innovation,nis,update,rejected))
    return tuple(rows)


def fixture(scenario):
    pattern = {
        "early": (Packet("step",2,2,F(2)),),
        "late": (Packet("step",2,4,F(2)),),
        "missing": (),
    }
    return (Packet("initial",1,1,F(0)), *pattern[scenario],
            Packet("after",3,3,F(2)), Packet("tail",4,4,F(2)))


def numerical(rows):
    return tuple((r.estimate,r.variance,r.innovation,r.nis,r.update) for r in rows)


class Checks(unittest.TestCase):
    def test_same_packet_different_admission(self):
        e,l,m = (traces(fixture(k)) for k in ("early","late","missing"))
        self.assertEqual(e[0:2],l[0:2])
        self.assertEqual(e[2].estimate,F(5,4))
        self.assertEqual((l[2].estimate,l[2].variance),(0,F(5,3)))
        self.assertEqual(l[3].update,"after")
        self.assertEqual((l[4].rejected,l[4].update),(("step",),"tail"))
        self.assertEqual(numerical(l),numerical(m))

    def test_hindsight_distinct_and_published_records_immutable(self):
        orig = traces(fixture("late"))
        snapshot = repr(orig)
        hindsight = traces(fixture("late"),replay=True)
        self.assertEqual(repr(orig), snapshot)
        self.assertTrue(all(row.stream=="ONLINE" for row in orig))
        self.assertTrue(all(row.stream=="RETROSPECTIVE" for row in hindsight))
        self.assertEqual(numerical(hindsight),numerical(traces(fixture("early"))))
        self.assertNotEqual(hindsight[2].estimate,orig[2].estimate)
        self.assertEqual(numerical(traces(fixture("missing"),replay=True)),
                         numerical(traces(fixture("missing"))))

    def test_no_measurement_means_no_innovation(self):
        a=traces(())
        self.assertEqual([r.variance for r in a],list(range(1,7)))
        self.assertTrue(all(r.innovation is None and r.nis is None for r in a))
        self.assertTrue(all(r.estimate == 0 and r.update is None for r in a))

    def test_wrong_q_holds_schedule_and_r_fixed(self):
        ok,wrong = (traces(fixture("late"),q) for q in (F(1),F(0)))
        self.assertEqual([r.update for r in ok],[r.update for r in wrong])
        self.assertEqual(wrong[3].estimate,F(2,3))
        self.assertEqual(wrong[3].nis,F(8,3))
        self.assertLess(ok[3].nis,wrong[3].nis)
        self.assertLess(abs(ok[3].estimate-TRUTH[3]),abs(wrong[3].estimate-TRUTH[3]))
        self.assertGreater(ok[3].variance,wrong[3].variance)

    def test_input_order_not_packet_time(self):
        a=fixture("late")
        for mode in (False,True):
            self.assertEqual(traces(a,replay=mode),traces(a[::-1],replay=mode))

    def test_refuse_invalid_model_and_timeline(self):
        for a,q in (((Packet("bad",2,1,F(0)),),F(1)), ((),F(-1)),
                    ((Packet("a",1,1,F(0)),Packet("b",1,1,F(0))),F(1))):
            with self.assertRaises(ValueError):
                traces(a,q)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--demo"]:
        for title,a in (("early",traces(fixture("early"))),("late",traces(fixture("late"))),
                        ("missing",traces(fixture("missing"))),
                        ("late retrospective",traces(fixture("late"),replay=True)),
                        ("late Q=0",traces(fixture("late"),F(0)))):
            print(title)
            for row in a:
                print(" ",row.stream,row.tick,row.estimate,row.variance,
                      row.innovation,row.nis,row.update,row.rejected)
    else:
        unittest.main()
