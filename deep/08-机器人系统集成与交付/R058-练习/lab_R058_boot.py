"""Inert event provenance examples using fake boot labels."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Event:
    producer: str
    boot: str
    seq: int
    tick: int
    stage: str


def durations(rows):
    stages = {}
    for row in rows:
        if not row.producer or not row.boot or row.seq < 0 or row.tick < 0:
            raise ValueError("invalid event")
        if row.stage not in ("input", "result"):
            raise ValueError("unsupported stage")
        pair = stages.setdefault((row.producer, row.boot, row.seq), {})
        if row.stage in pair:
            raise ValueError("duplicate stage")
        pair[row.stage] = row.tick
    completed = {}
    pending = {}
    for key, pair in stages.items():
        if len(pair) == 1:
            pending[key] = "missing-result" if "input" in pair else "missing-input"
        else:
            span = pair["result"] - pair["input"]
            if span < 0:
                raise ValueError("reversed per-boot chronology")
            completed[key] = span
    return completed, pending


class Tests(unittest.TestCase):
    def test_reboot_sequence_reuse(self):
        rows = [Event("toy", "A", 7, 11, "input"), Event("toy", "B", 7, 1, "result")]
        self.assertEqual(durations(rows), ({}, {("toy", "A", 7): "missing-result",
                                               ("toy", "B", 7): "missing-input"}))

    def test_both_span_and_merge_order(self):
        rows = [Event("toy", "A", 1, 30, "input"), Event("toy", "A", 1, 36, "result"),
                Event("toy", "B", 1, 2, "input"), Event("toy", "B", 1, 5, "result")]
        expected = ({("toy", "A", 1): 6, ("toy", "B", 1): 3}, {})
        self.assertEqual(durations(rows), expected)
        self.assertEqual(durations(reversed(rows)), expected)

    def test_distinct_producers(self):
        rows = [Event("toy1", "A", 1, 1, "input"), Event("toy2", "A", 1, 2, "result")]
        self.assertEqual(len(durations(rows)[1]), 2)
        self.assertEqual(durations(rows)[0], {})

    def test_duplicate_not_silent_last_wins(self):
        row = Event("toy", "A", 1, 1, "input")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            durations([row, row])

    def test_reversed_and_unknown(self):
        with self.assertRaisesRegex(ValueError, "reversed"):
            durations([Event("toy", "A", 1, 5, "input"), Event("toy", "A", 1, 3, "result")])
        with self.assertRaisesRegex(ValueError, "invalid"):
            durations([Event("toy", "", 1, 3, "result")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
