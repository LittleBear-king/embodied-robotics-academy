"""Synthetic two FIFO stations; does not interact with real queues or clocks."""
from dataclasses import dataclass
import sys
import unittest


@dataclass(frozen=True)
class Job:
    key: int
    arrival: int
    first_work: int
    second_work: int


JOBS=((0,0),(1,2),(2,4),(3,6))


def fixture(mode):
    d={"slow first":(3,1),"slow second":(1,3),"balanced":(1,1)}[mode]
    return tuple(Job(i,t,*d) for i,t in JOBS)


def track(jobs):
    if tuple(j.key for j in jobs)!=tuple(range(len(jobs))) or not jobs or any(
            j.arrival<0 or j.first_work<=0 or j.second_work<=0 for j in jobs):
        raise ValueError("invalid synthetic map")
    if any(a.arrival>b.arrival for a,b in zip(jobs,jobs[1:])):
        raise ValueError("arrival order reversed")
    fprev=sprev=0
    rows=[]
    for j in jobs:
        fs=max(j.arrival,fprev)
        fe=fs+j.first_work
        ss=max(fe,sprev)
        se=ss+j.second_work
        rows.append((j.key,j.arrival,fs,fe,ss,se))
        fprev,sprev=fe,se
    return tuple(rows)


def occupancy(rows, layer):
    if layer not in (0,1):
        raise ValueError("unknown layer")
    enq,start = (1,2) if layer==0 else (3,4)
    return tuple(sum(r[enq]<=t<r[start] for r in rows) for t in range(rows[-1][-1]+1))


def report(rows):
    a,b=tuple(occupancy(rows,i) for i in (0,1))
    return {"end_to_end":tuple(r[-1]-r[1] for r in rows),
            "first_wait":tuple(r[2]-r[1] for r in rows),
            "second_wait":tuple(r[4]-r[3] for r in rows),
            "first_excess_tick":next(((t,tuple(i for i,q in enumerate((a,b)) if q[t]>0))
                                      for t in range(len(a)) if a[t] or b[t]),None),
            "waiting_area":(sum(a),sum(b))}


class Checks(unittest.TestCase):
    def test_equal_tail_different_stage(self):
        a,b=(report(track(fixture(x))) for x in ("slow first","slow second"))
        self.assertEqual(a["end_to_end"],(4,5,6,7))
        self.assertEqual(a["end_to_end"],b["end_to_end"])
        self.assertEqual(a["first_excess_tick"],(2,(0,)))
        self.assertEqual(b["first_excess_tick"],(3,(1,)))
        self.assertEqual(a["waiting_area"],(6,0))
        self.assertEqual(b["waiting_area"],(0,6))

    def test_area_and_path(self):
        for mode in ("slow first","slow second","balanced"):
            rows=track(fixture(mode))
            for a,s,e,t,u in (r[1:] for r in rows):
                self.assertEqual(u-a,(s-a)+(e-s)+(t-e)+(u-t))
            self.assertEqual(report(rows)["waiting_area"],
                             (sum(r[2]-r[1] for r in rows),sum(r[4]-r[3] for r in rows)))

    def test_first_tie_preserves_both_layers(self):
        inputs=(Job(0,0,1,5),Job(1,1,1,1),Job(2,2,1,1),Job(3,2,1,1))
        self.assertEqual(report(track(inputs))["first_excess_tick"],(2,(0,1)))

    def test_throughput_by_workload_not_total_work(self):
        dispersed=tuple(Job(k,4*k,3,1) for k in range(4))
        self.assertEqual(report(track(dispersed))["end_to_end"],(4,4,4,4))
        self.assertIsNone(report(track(dispersed))["first_excess_tick"])

    def test_balanced_and_validation(self):
        self.assertIsNone(report(track(fixture("balanced")))["first_excess_tick"])
        with self.assertRaises(ValueError):
            track((Job(0,1,2,2),Job(1,0,2,2)))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for mode in ("slow first","slow second","balanced"):
            rows=track(fixture(mode))
            print(mode,rows,report(rows))
    else:
        sys.exit("use --test or no argument")
