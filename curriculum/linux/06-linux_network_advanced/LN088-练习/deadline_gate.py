"""Finite in-memory FIFO deadline arithmetic; no networking, files, or devices."""
from dataclasses import dataclass, replace
from itertools import product
from fractions import Fraction
import json
import sys
import unittest


@dataclass(frozen=True)
class Job:
    key: str
    group: str
    arrival: int
    predicted: int
    actual: int
    deadline: int


def validate(jobs, kind):
    if kind not in ("unguarded", "gate"):
        raise ValueError("unknown kind")
    seen = set()
    for j in jobs:
        if (type(j.key) is not str or not j.key or j.key in seen or j.group not in ("A", "B")
            or any(type(x) is not int for x in (j.arrival, j.predicted, j.actual, j.deadline))
            or min(j.arrival, j.deadline) < 0 or min(j.predicted, j.actual) <= 0):
            raise ValueError("invalid demand")
        seen.add(j.key)


def run(jobs, kind):
    validate(jobs, kind)
    p_end = end = 0
    result = []
    for j in sorted(jobs, key=lambda j: (j.arrival, j.key)):
        projected = max(j.arrival, p_end) + j.predicted
        if kind == "gate" and projected > j.deadline:
            result.append((j, projected, None, None, "rejected"))
            continue
        p_end = projected
        start = max(j.arrival, end)
        end = start + j.actual
        result.append((j, projected, start, end, "on_time" if end <= j.deadline else "late"))
    return result


def occupancy_oracle(jobs, kind):
    # Independently reserve the earliest contiguous free positive-length block.
    predicted, realized = set(), set()
    records = {}
    def block(slots, earliest, length):
        for start in range(earliest, max(slots, default=earliest) + length + 2):
            cells = set(range(start, start+length))
            if not cells.intersection(slots):
                return cells
        raise AssertionError("finite search failed")
    for j in sorted(jobs, key=lambda j: (j.arrival, j.key)):
        pred = block(predicted, j.arrival, j.predicted)
        end = max(pred) + 1
        if kind == "gate" and end > j.deadline:
            records[j.key] = (end, None, None)
        else:
            act = block(realized, j.arrival, j.actual)
            records[j.key] = (end, min(act), max(act)+1)
            predicted.update(pred)
            realized.update(act)
    return records


def p95(xs):
    vals = sorted(xs)
    n = len(vals)
    return vals[(95*n+99)//100-1] if n else None


def audit(rows):
    report = {}
    for g in ("A", "B", "ALL"):
        subset = [x for x in rows if g == "ALL" or x[0].group == g]
        n = len(subset)
        on_time = sum(s=="on_time" for _,_,_,_,s in subset)
        late = sum(s=="late" for _,_,_,_,s in subset)
        report[g] = {"offered": n, "on_time": on_time, "late": late, "rejected": n-on_time-late,
                     "on_time_per_offered": str(Fraction(on_time,n)) if n else None,
                     "busy": sum(j.actual for j,_,_,end,_ in subset if end is not None),
                     "response_p95": p95(end-j.arrival for j,_,_,end,_ in subset if end is not None),
                     "wait_p95": p95(start-j.arrival for j,_,start,_,_ in subset if start is not None)}
    return report


BASE = [Job("01", "A",0,4,4,3),Job("02","B",0,1,1,2),
        Job("03","A",1,1,1,4),Job("04","B",2,2,2,6),
        Job("05","A",8,1,1,10)]


def examples():
    return {
      "unguarded": audit(run(BASE,"unguarded")),
      "gate": audit(run(BASE,"gate")),
      "underestimate": audit(run([replace(j,actual=4) if j.key=="02" else j for j in BASE],"gate")),
      "tie": audit(run([Job("01","A",0,2,2,5), Job("02","B",0,1,1,1)],"gate")),
      "tie_reverse": audit(run([Job("02","A",0,2,2,5), Job("01","B",0,1,1,1)],"gate")),
    }


class TestGate(unittest.TestCase):
    def test_fixed_cases(self):
        x=examples()
        self.assertEqual(x["unguarded"]["ALL"],{"on_time":1,"late":4,"rejected":0,
            "offered":5,"on_time_per_offered":"1/5","busy":9,"response_p95":6,"wait_p95":4})
        self.assertEqual(x["gate"]["ALL"],{"on_time":4,"late":0,"rejected":1,
            "offered":5,"on_time_per_offered":"4/5","busy":5,"response_p95":2,"wait_p95":0})
        self.assertEqual(x["underestimate"]["ALL"]["late"],3)
        self.assertEqual(x["tie"]["B"]["rejected"],1)
        self.assertEqual(x["tie_reverse"]["ALL"]["on_time"],2)

    def test_capacity_and_identity(self):
        for a,b,pa,pb,aa,ab,da,db in product(range(2),range(2),range(1,3),range(1,3),
            range(1,3),range(1,3),range(1,5),range(1,5)):
            js=(Job("01","A",a,pa,aa,da),Job("02","B",b,pb,ab,db))
            for mode in ("gate","unguarded"):
                ref=occupancy_oracle(js,mode)
                rows=run(js,mode)
                self.assertEqual({j.key:(p,s,e) for j,p,s,e,_ in rows},ref)
                self.assertEqual(run(js[::-1],mode),rows)
                if mode=="gate" and all(j.actual <= j.predicted for j in js):
                    self.assertEqual(audit(rows)["ALL"]["late"],0)
                d=audit(rows)["ALL"]
                self.assertEqual(d["offered"],d["on_time"]+d["late"]+d["rejected"])

    def test_equal_dont_reject(self):
        r=run([Job("j","A",3,2,2,5)],"gate")
        self.assertEqual(r[0][-1],"on_time")

    def test_no_samples_and_invalid(self):
        r=audit(run([Job("j","A",3,2,2,4)],"gate"))
        self.assertIsNone(r["A"]["response_p95"])
        self.assertEqual(r["A"]["on_time_per_offered"],"0")
        self.assertIsNone(r["B"]["on_time_per_offered"])
        for jobs, mode in ((BASE+BASE,"gate"),([replace(BASE[0],actual=True)],"gate"),(BASE,"bad")):
            with self.assertRaises(ValueError):
                run(jobs,mode)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(examples(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
