"""Offline, synthetic interval ledger. Does not start workloads or read real clocks."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Stage:
    name: str
    enqueued: int
    start: int
    end: int
    due: int


@dataclass(frozen=True)
class Alternative:
    name: str
    start: int
    end: int


REFERENCE = (
    Stage("sample", 0, 0, 2, 3),
    Stage("estimate", 2, 2, 5, 6),
    Stage("report", 5, 5, 7, 9),
)
SIDE = Alternative("unrelated preview", 3, 6)


def inspect(stages, other=SIDE):
    if tuple(s.name for s in stages) != tuple(s.name for s in REFERENCE):
        raise ValueError("wrong or incomplete fixture chain")
    if any(not 0 <= s.enqueued <= s.start <= s.end or s.due < 0 for s in stages):
        raise ValueError("invalid stage interval")
    if any(b.enqueued != a.end for a, b in zip(stages, stages[1:])):
        raise ValueError("not the fixed sequential contract")
    if not 0 <= other.start <= other.end:
        raise ValueError("invalid other observation")
    result = {}
    for s in stages:
        overlap = max(0, min(s.start, other.end) - max(s.enqueued, other.start))
        result[s.name] = (s.start-s.enqueued, s.end-s.start, s.end-s.due, overlap)
    over = tuple(name for name, (_, _, late, _) in result.items() if late > 0)
    return result, (over[0] if over else None), over


def cases():
    # All rows generated explicitly, not scheduler traces or real durations.
    a, b, c = REFERENCE
    return {
        "baseline": (REFERENCE, SIDE),
        "long_compute": ((a, replace(b, end=8), replace(c, enqueued=8, start=8, end=10)), SIDE),
        "queue_wait": ((a, replace(b, start=5, end=8), replace(c, enqueued=8, start=8, end=10)), SIDE),
        "same_wait_no_overlap": ((a, replace(b, start=5, end=8),
                                   replace(c, enqueued=8, start=8, end=10)),
                                  Alternative("unrelated preview", 6, 9)),
        "final_only": ((a, b, replace(c, start=8, end=10)), SIDE),
        "exact_due": ((a, b, replace(c, start=7, end=9)), SIDE),
    }


class Checks(unittest.TestCase):
    def verdict(self, name):
        return inspect(*cases()[name])

    def test_reference_and_exact_boundary(self):
        self.assertEqual(self.verdict("baseline")[1:], (None, ()))
        self.assertEqual(self.verdict("exact_due")[0]["report"][2], 0)
        self.assertIsNone(self.verdict("exact_due")[1])

    def test_same_end_different_local_cost(self):
        work = self.verdict("long_compute")
        wait = self.verdict("queue_wait")
        self.assertEqual(work[2], wait[2])
        self.assertEqual(work[0]["estimate"], (0, 6, 2, 0))
        self.assertEqual(wait[0]["estimate"], (3, 3, 2, 2))
        self.assertEqual(work[0]["report"][1:3], wait[0]["report"][1:3])

    def test_overlap_not_causal_or_required(self):
        both = self.verdict("queue_wait")
        apart = self.verdict("same_wait_no_overlap")
        self.assertEqual(both[2], apart[2])
        self.assertEqual(both[0]["estimate"][:3], apart[0]["estimate"][:3])
        self.assertEqual(apart[0]["estimate"][3], 0)

    def test_final_gate_and_unaffected_control(self):
        self.assertEqual(self.verdict("final_only")[1:], ("report", ("report",)))
        for stages, _ in cases().values():
            self.assertEqual(stages[0], REFERENCE[0])

    def test_sequential_conservation_and_offset(self):
        for stages, other in cases().values():
            evidence = inspect(stages, other)[0]
            self.assertEqual(sum(v[0]+v[1] for v in evidence.values()),
                             stages[-1].end-stages[0].enqueued)
            shifted = tuple(replace(s, enqueued=s.enqueued+17, start=s.start+17,
                                    end=s.end+17, due=s.due+17) for s in stages)
            aux = replace(other, start=other.start+17, end=other.end+17)
            self.assertEqual(inspect(stages, other), inspect(shifted, aux))

    def test_identity_and_times_are_contract(self):
        a, b, c = REFERENCE
        for invalid in ((b,a,c), (a,replace(b,enqueued=1),c), (a,b,replace(c,end=4))):
            with self.assertRaises(ValueError):
                inspect(invalid)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        for name, example in cases().items():
            print(name, inspect(*example))
    else:
        sys.exit("use --test or no argument")
