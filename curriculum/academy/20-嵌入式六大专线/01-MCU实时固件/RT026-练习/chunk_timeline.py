from dataclasses import dataclass
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Job:
    name: str
    release: int
    rank: int
    deadline: int
    chunks: tuple


def check(jobs, mode):
    if mode not in ("preempt", "cooperate"):
        raise ValueError("mode")
    if len({j.name for j in jobs}) != len(jobs):
        raise ValueError("duplicate name")
    if len({j.rank for j in jobs}) != len(jobs):
        raise ValueError("duplicate rank")
    if any(j.release < 0 or j.deadline < j.release or not j.chunks
           or any(x <= 0 for x in j.chunks) for j in jobs):
        raise ValueError("job contract")


def events(jobs, mode):
    check(jobs, mode)
    order = sorted(jobs, key=lambda j: j.rank)
    todo = {j.name: list(j.chunks)[::-1] for j in jobs}
    t = 0
    trace, finished = [], {}
    while len(finished) < len(jobs):
        chosen = next((j for j in order if j.release <= t and todo[j.name]), None)
        if chosen is None:
            edge = min(j.release for j in jobs if todo[j.name])
            trace.extend([None] * (edge - t))
            t = edge
            continue
        q = todo[chosen.name]
        end = t + q[-1]
        if mode == "preempt":
            end = min([end] + [j.release for j in order
                               if j.rank < chosen.rank and t < j.release < end])
        trace.extend([chosen.name] * (end - t))
        q[-1] -= end - t
        if q[-1] == 0:
            q.pop()
        t = end
        if not q:
            finished[chosen.name] = end
    return trace, finished


def slots(jobs, mode):
    check(jobs, mode)
    owners = []
    ended = {}
    work = {j.name: [i for i, n in enumerate(j.chunks) for _ in range(n)] for j in jobs}
    lock = None
    for t in range(max((j.release for j in jobs), default=0)
                   + sum(sum(j.chunks) for j in jobs)):
        ready = [j for j in jobs if j.release <= t and work[j.name]]
        selected = lock if lock is not None else min(ready, key=lambda j: j.rank, default=None)
        owners.append(None if selected is None else selected.name)
        if selected is not None:
            plan = work[selected.name]
            chunk = plan.pop(0)
            if not plan:
                ended[selected.name] = t + 1
            lock = selected if mode == "cooperate" and plan and plan[0] == chunk else None
        if len(ended) == len(jobs):
            break
    return owners, ended


def cases():
    yield "tail", [
        Job("L", 0, 1, 6, (4,)), Job("H", 1, 0, 3, (1,))]
    yield "split", [
        Job("L", 0, 1, 6, (2, 2)), Job("H", 1, 0, 3, (1,))]
    yield "loose_H", [
        Job("L", 0, 1, 4, (4,)), Job("H", 1, 0, 7, (2,))]
    yield "synchronous", [
        Job("L", 0, 1, 6, (4,)), Job("H", 0, 0, 3, (1,))]


def report():
    out = {}
    for name, jobs in cases():
        out[name] = {}
        for mode in ("preempt", "cooperate"):
            trace, finish = events(jobs, mode)
            out[name][mode] = dict(trace=trace, finish=finish,
                                   late=sorted(j.name for j in jobs
                                               if finish[j.name] > j.deadline))
    return out


class Tests(unittest.TestCase):
    def test_witnesses(self):
        r = report()
        self.assertEqual(r["tail"]["preempt"]["finish"], {"H": 2, "L": 5})
        self.assertEqual(r["tail"]["cooperate"]["finish"], {"H": 5, "L": 4})
        self.assertEqual(r["tail"]["cooperate"]["late"], ["H"])
        self.assertEqual(r["split"]["cooperate"]["trace"], list("LLHLL"))
        self.assertEqual(r["split"]["cooperate"]["late"], [])
        self.assertEqual(r["loose_H"]["preempt"]["late"], ["L"])
        self.assertEqual(r["loose_H"]["cooperate"]["late"], [])
        self.assertEqual(r["synchronous"]["preempt"], r["synchronous"]["cooperate"])

    def test_grid(self):
        n = 0
        for a, b, c, p, q, r, mode in product(
                range(3), range(3), range(3), range(1, 3), range(1, 3),
                range(1, 4), ("preempt", "cooperate")):
            jobs = [Job("L", a, 2, 5, (p, q)), Job("H", b, 0, 4, (r,)),
                    Job("M", c, 1, 6, (q, p))]
            ours, finished = events(jobs, mode)
            self.assertEqual((ours, finished), slots(jobs, mode))
            for j in jobs:
                self.assertEqual(ours.count(j.name), sum(j.chunks))
                self.assertGreaterEqual(ours.index(j.name), j.release)
            n += 1
        self.assertEqual(n, 648)

    def test_reject(self):
        a = Job("a", 0, 0, 1, (1,))
        for jobs in [[a, a], [a, Job("b", 0, 0, 2, (1,))],
                     [Job("c", 0, 1, 2, (0,))],
                     [Job("c", -1, 1, 2, (1,))],
                     [Job("c", 2, 1, 1, (1,))]]:
            for impl in (events, slots):
                with self.assertRaises(ValueError):
                    impl(jobs, "preempt")
        self.assertEqual(events([], "preempt"), ([], {}))
        self.assertEqual(slots([], "preempt"), ([], {}))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
