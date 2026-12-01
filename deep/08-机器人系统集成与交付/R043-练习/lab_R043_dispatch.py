"""Two imaginary lanes and integer slots. Never uses OS scheduling or threads."""
from collections import deque
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Job:
    name: str
    ready: int
    priority: int
    mask: tuple


def model(priority=1, dependency_mask=(0,), last=5, lane_count=2):
    if not dependency_mask or not set(dependency_mask) <= set(range(lane_count)):
        raise ValueError("empty or impossible simulated placement")
    jobs = [Job("dependency", 0, 1, dependency_mask)] + [
        Job(f"fast{i}", i, priority, (0,)) for i in range(last + 1)
    ]
    waiting, trace = deque(), []
    for tick in range(last + 1):
        waiting.extend(j for j in jobs if j.ready == tick)
        for lane in range(lane_count):
            choices = [j for j in waiting if lane in j.mask]
            if choices:
                selected = max(choices, key=lambda j: j.priority)
                trace.append((tick, lane, selected.name, tick - selected.ready))
                waiting.remove(selected)
    return tuple(trace), tuple(j.name for j in waiting)


class Tests(unittest.TestCase):
    def test_measure_baseline(self):
        trace, left = model()
        self.assertEqual(trace, ((0,0,"dependency",0), (1,0,"fast0",1),
                                 (2,0,"fast1",1), (3,0,"fast2",1),
                                 (4,0,"fast3",1), (5,0,"fast4",1)))
        self.assertEqual(left, ("fast5",))

    def test_priority_hurts_dependency(self):
        trace, left = model(priority=2)
        self.assertEqual(trace, tuple((i,0,f"fast{i}",0) for i in range(6)))
        self.assertEqual(left, ("dependency",))

    def test_flexible_or_partitioned(self):
        for mask in ((0,1), (1,)):
            trace, left = model(priority=2, dependency_mask=mask)
            self.assertEqual(trace[:2], ((0,0,"fast0",0), (0,1,"dependency",0)))
            self.assertEqual(left, ())

    def test_duplicate_forbidden(self):
        trace, left = model(priority=0, dependency_mask=(0,1))
        self.assertEqual(sum(name == "dependency" for _,_,name,_ in trace), 1)
        self.assertEqual(left, ("fast5",))

    def test_conservation_and_eligibility(self):
        for p, mask in ((1,(0,)), (2,(0,)), (2,(0,1))):
            trace, left = model(p, mask)
            seen = [name for _,_,name,_ in trace]
            self.assertCountEqual(seen + list(left), ["dependency"] + [f"fast{i}" for i in range(6)])
            self.assertEqual(len({(t,lane) for t,lane,_,_ in trace}), len(trace))
            for _, lane, name, age in trace:
                self.assertIn(lane, mask if name == "dependency" else (0,))
                self.assertGreaterEqual(age, 0)

    def test_extension_is_not_infinite_proof(self):
        _, left = model(priority=2, last=29)
        self.assertEqual(left, ("dependency",))

    def test_invalid(self):
        for mask in ((), (2,), (0,2)):
            with self.assertRaises(ValueError):
                model(dependency_mask=mask)


if __name__ == "__main__":
    unittest.main(verbosity=2)
