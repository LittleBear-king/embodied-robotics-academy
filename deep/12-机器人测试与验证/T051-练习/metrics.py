"""Five distinct units for a synthetic observation ledger, no real resource sampling."""
from dataclasses import dataclass, replace
from fractions import Fraction
import sys
import unittest


@dataclass(frozen=True)
class Row:
    seq: int
    arrival_ms: int
    completion_ms: int | None
    correct: bool | None
    cost: int


ARRIVALS = (0, 2, 4, 6, 8, 10)
LIMIT_MS = 20


def example(name):
    shapes = {
        "compact": ((2, True),(4, True),(8, True),(9, False),(12, True),(None,None)),
        "batch": ((7, True),(7, True),(7, True),(14, True),(14, True),(14, True)),
        "skip": ((1, True),(3, True),(5, True),(None,None),(None,None),(None,None)),
    }
    costs = {"compact":(3,3,3,4,3,2),"batch":(1,1,1,2,1,1),"skip":(2,2,2,0,0,0)}
    return tuple(Row(i,a,end,ok,cost) for i,(a,(end,ok),cost) in
                 enumerate(zip(ARRIVALS,shapes[name],costs[name])))


def summarize(rows, lo=0, hi=LIMIT_MS):
    if hi <= lo or tuple(r.seq for r in rows) != tuple(range(len(ARRIVALS))):
        raise ValueError("need the entire fixture scope and a nonempty window")
    for i,r in enumerate(rows):
        if (r.arrival_ms != ARRIVALS[i] or not lo <= r.arrival_ms < hi
            or type(r.cost) is not int or r.cost < 0
            or ((r.completion_ms is None) != (r.correct is None))
            or (r.completion_ms is not None
                and (type(r.completion_ms) is not int or type(r.correct) is not bool
                     or not r.arrival_ms <= r.completion_ms < hi))):
            raise ValueError("invalid fixture row")
    completed = [r for r in rows if r.completion_ms is not None]
    good = [r for r in completed if r.correct]
    latency = tuple(r.completion_ms-r.arrival_ms for r in completed)
    times = sorted(r.completion_ms for r in completed)
    gaps = tuple(b-a for a,b in zip(times,times[1:]))
    jitter = max(gaps)-min(gaps) if gaps else None
    return {
        "function": (len(good),len(completed)-len(good),len(rows)-len(completed)),
        "latency_ms_completed_only": latency,
        "output_gap_span_ms": jitter,
        "good_per_second": Fraction(1000*len(good),hi-lo),
        "virtual_resource_units_all_attempts": sum(r.cost for r in rows),
    }


class Checks(unittest.TestCase):
    def test_hand_values(self):
        self.assertEqual(summarize(example("compact")),{
            "function":(4,1,1),"latency_ms_completed_only":(2,2,4,3,4),
            "output_gap_span_ms":3,"good_per_second":200,
            "virtual_resource_units_all_attempts":18,
        })

    def test_batched_throughput_tradeoff(self):
        a,b = (summarize(example(n)) for n in ("compact","batch"))
        self.assertGreater(b["good_per_second"],a["good_per_second"])
        self.assertGreater(max(b["latency_ms_completed_only"]),max(a["latency_ms_completed_only"]))
        self.assertEqual(b["output_gap_span_ms"],7)
        self.assertEqual(b["virtual_resource_units_all_attempts"],7)

    def test_survivorship_tradeoff(self):
        a,b = (summarize(example(n)) for n in ("compact","skip"))
        self.assertLess(max(b["latency_ms_completed_only"]),max(a["latency_ms_completed_only"]))
        self.assertEqual(b["function"],(3,0,3))
        self.assertLess(b["good_per_second"],a["good_per_second"])

    def test_output_offset_changes_latency_not_gap_or_throughput(self):
        group = example("compact")
        moved = tuple(replace(r,completion_ms=r.completion_ms+2)
                      if r.completion_ms is not None else r for r in group)
        a,b = summarize(group),summarize(moved)
        self.assertEqual(b["latency_ms_completed_only"],
                         tuple(x+2 for x in a["latency_ms_completed_only"]))
        for k in a.keys()-{"latency_ms_completed_only"}:
            self.assertEqual(a[k],b[k])

    def test_missing_not_zero_jitter_when_one_completion(self):
        original = example("skip")
        group = (original[0],*(replace(r,completion_ms=None,correct=None) for r in original[1:]))
        out = summarize(group)
        self.assertEqual(out["function"],(1,0,5))
        self.assertIsNone(out["output_gap_span_ms"])

    def test_reject_wrong_window_instead_of_silently_dropping(self):
        with self.assertRaises(ValueError):
            summarize(example("batch"),hi=14)
        with self.assertRaises(ValueError):
            summarize(example("compact")[:-1])


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for key in ("compact","batch","skip"):
            print(key,summarize(example(key)))
    else:
        sys.exit("use --test or no argument")
