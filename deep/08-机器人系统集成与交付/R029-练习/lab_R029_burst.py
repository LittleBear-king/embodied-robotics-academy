#!/usr/bin/env python3
"""Byte-fluid slot model over synthetic records: no sockets, devices, or services."""
from collections import deque
from dataclasses import dataclass
import unittest

CAPACITY = 1_000
RESERVE = 200
TICKS = 40
DEADLINE = 2


@dataclass(frozen=True)
class Traffic:
    family: str
    sequence: int
    release: int
    size: int


def workload(control_bytes=200):
    return [Traffic("image", 0, 0, 8_000), Traffic("log", 0, 0, 5_000),
            *[Traffic("control", t//5, t, control_bytes) for t in range(0, TICKS, 5)]]


def drain(queue, quota, finish, completed):
    consumed = 0
    while queue and quota:
        job, remaining = queue[0]
        step = min(remaining, quota)
        quota -= step
        consumed += step
        if step == remaining:
            queue.popleft()
            completed[job] = finish
        else:
            queue[0] = (job, remaining-step)
    return consumed


def replay(jobs, isolated, ticks=TICKS, reserve=RESERVE):
    if not 0 <= reserve <= CAPACITY:
        raise ValueError("invalid reserve")
    ctrl, bulk = deque(), deque()
    completed = {}
    volume = 0
    for t in range(ticks):
        for job in jobs:
            if job.release == t:
                queue = ctrl if isolated and job.family == "control" else bulk
                queue.append((job, job.size))
        if isolated:
            volume += drain(ctrl, reserve, t+1, completed)
        volume += drain(bulk, CAPACITY-reserve if isolated else CAPACITY, t+1, completed)
    left = sum(remaining for _, remaining in (*ctrl, *bulk))
    return completed, volume, left


def delays(completed, family="control"):
    return [end-job.release for job, end in completed.items() if job.family == family]


class BurstChecks(unittest.TestCase):
    def test_average_and_peak_different_windows(self):
        jobs = workload()
        total = sum(j.size for j in jobs)
        peak = sum(j.size for j in jobs if j.release == 0)
        self.assertEqual(total//TICKS, 365)
        self.assertEqual(peak, 13_200)
        self.assertLess(total/TICKS, CAPACITY)
        self.assertGreater(peak, CAPACITY)

    def test_fifo_predictable_control_misses(self):
        done, sent, left = replay(workload(), isolated=False)
        self.assertEqual(delays(done), [14,9,4,1,1,1,1,1])
        self.assertEqual(sum(d > DEADLINE for d in delays(done)), 3)
        self.assertEqual((sent,left), (14_600,0))

    def test_reserved_service_protects_control_costs_bulk_completion(self):
        done, sent, left = replay(workload(), isolated=True)
        self.assertEqual(delays(done), [1]*8)
        self.assertEqual(delays(done,"image"), [10])
        self.assertEqual(delays(done,"log"), [17])
        self.assertEqual((sent,left), (14_600,0))

    def test_reservation_is_not_a_universal_guarantee(self):
        done, _, left = replay(workload(450), isolated=True)
        self.assertEqual(delays(done), [3]*8)
        self.assertTrue(all(d > DEADLINE for d in delays(done)))
        self.assertEqual(left,0)

    def test_no_completion_is_not_a_success(self):
        done, sent, left = replay(workload(), isolated=False, ticks=3)
        self.assertEqual(delays(done), [])
        self.assertEqual((sent,left), (3_000,10_200))
        arrived_control = sum(j.family == "control" and j.release < 3 for j in workload())
        self.assertEqual(arrived_control-len(delays(done)),1)

    def test_delay_includes_service_and_equality_rule(self):
        job = Traffic("control", 0, 0, 400)
        done, _, _ = replay([job], isolated=True)
        self.assertEqual(delays(done), [2])
        self.assertFalse(delays(done)[0] > DEADLINE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
