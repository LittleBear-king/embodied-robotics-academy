import itertools
import unittest
from model import fixture,simulate

def tick_oracle(c,mode):
    h=c["horizon"]
    # Enumerate slots by membership in the lattice, not Python range with stride.
    ideal={t for t in range(h) if t>=c["phase"] and (t-c["phase"]) % c["period"]==0}
    starts,ends,skips={},{},set()
    job=None
    remaining=0
    for t in range(h+1):
        if job is not None:
            remaining-=1
            if remaining==0:
                ends[job]=t
                job=None
        eligible={r for r in ideal if r<=t}-set(starts)-skips
        if job is None and t in c["opportunities"] and eligible:
            job=(min if mode=="fifo" else max)(eligible)
            starts[job]=t
            if mode=="latest":
                skips |= eligible-{job}
            remaining=c["cost"]
    return {r:(starts.get(r),ends.get(r),"dropped" if r in skips else
            ("unobserved" if r not in ends else ("late" if ends[r]-r>c["deadline"] else "on-time")))
            for r in ideal}

class TestClock(unittest.TestCase):
    def test_reference(self):
        c=fixture()
        self.assertEqual(simulate(c,"fifo")["counts"],{"on-time":1,"late":1,"dropped":0,"unobserved":2})
        self.assertEqual(simulate(c,"latest")["counts"],{"on-time":2,"late":0,"dropped":1,"unobserved":1})

    def test_independent_tick(self):
        horizon=5
        for period,deadline,cost in itertools.product((2,3),(1,2,3),(1,2,3)):
            for phase in range(period):
                for mask in itertools.product((0,1),repeat=horizon):
                    c=dict(phase=phase,period=period,deadline=deadline,horizon=horizon,
                           cost=cost,opportunities=[i for i,v in enumerate(mask) if v])
                    for mode in ("fifo","latest"):
                        row=simulate(c,mode)
                        self.assertEqual({k:(v["start"],v["finish"],v["result"])
                                          for k,v in row["events"].items()},tick_oracle(c,mode))
                        self.assertEqual(sum(row["counts"].values()),len(row["events"]))

    def test_window_boundary(self):
        c=dict(phase=0,period=2,deadline=2,horizon=2,cost=2,opportunities=[0,1])
        r=simulate(c,"fifo")
        self.assertEqual(set(r["events"]),{0})
        self.assertEqual(r["events"][0],{"start":0,"finish":2,"result":"on-time"})

    def test_busy_is_not_drop(self):
        c=dict(phase=0,period=1,deadline=2,horizon=3,cost=3,opportunities=[0,1,2])
        a=simulate(c,"latest")
        self.assertEqual(a["counts"],{"on-time":0,"late":1,"dropped":0,"unobserved":2})

    def test_observation_gap(self):
        c=fixture()
        r=simulate(c|dict(opportunities=[]),"latest")
        self.assertEqual(r["counts"],{"on-time":0,"late":0,"dropped":0,"unobserved":4})

    def test_validate(self):
        c=fixture()
        for extra in (dict(phase=4),dict(deadline=0),dict(opportunities=[2,2]),
                      dict(opportunities=[18]),dict(cost=True),dict(opportunities=[11,2])):
            with self.assertRaises(ValueError):
                simulate(c|extra,"fifo")
