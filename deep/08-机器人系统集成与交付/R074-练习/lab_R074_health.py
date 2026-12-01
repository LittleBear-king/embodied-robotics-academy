"""Offline virtual state classification only; no operating system effects."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Record:
    tick: int
    initialized: bool
    dependency: bool
    heartbeat_age: int
    memory: int


def probe(row):
    if not 0 <= row.heartbeat_age <= row.tick or row.memory < 0:
        raise ValueError("invalid synthetic observation")
    if row.memory > 12:
        return "RESOURCE", False
    if not row.initialized:
        return ("STARTUP" if row.tick < 4 else "STARTUP_TIMEOUT"), False
    if row.heartbeat_age > 2:
        return "STALL", False
    return ("LIVE", row.dependency)


def disposition(reason, retries):
    if retries < 0:
        raise ValueError("negative retry budget")
    if reason in {"RESOURCE", "STARTUP_TIMEOUT"}:
        return "review"
    if reason == "STALL":
        return "restart-candidate" if retries else "review"
    if reason in {"STARTUP", "LIVE"}:
        return "observe"
    raise ValueError("unknown reason")


class Tests(unittest.TestCase):
    def test_startup_edge(self):
        self.assertEqual(probe(Record(3, False, True, 0, 10)), ("STARTUP", False))
        self.assertEqual(probe(Record(4, False, True, 0, 10)), ("STARTUP_TIMEOUT", False))

    def test_dependency_independent_of_liveness(self):
        self.assertEqual(probe(Record(6, True, False, 2, 12)), ("LIVE", False))
        self.assertEqual(probe(Record(6, True, True, 2, 12)), ("LIVE", True))
        self.assertEqual(disposition("LIVE", 2), "observe")

    def test_resource_mask_priority(self):
        self.assertEqual(probe(Record(6, True, True, 4, 13)), ("RESOURCE", False))
        self.assertEqual(disposition("RESOURCE", 3), "review")

    def test_stall_retries(self):
        reason, ready = probe(Record(6, True, True, 3, 12))
        self.assertFalse(ready)
        self.assertEqual(disposition(reason, 1), "restart-candidate")
        self.assertEqual(disposition(reason, 0), "review")

    def test_invalid_no_guess(self):
        for row in (Record(1, True, True, 2, 1), Record(1, True, True, 0, -1)):
            with self.assertRaises(ValueError):
                probe(row)
        with self.assertRaises(ValueError):
            disposition("other", 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
