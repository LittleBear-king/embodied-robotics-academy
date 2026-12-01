"""Paper-stage traces only. Not a real fault-injection or control interface."""
from collections import defaultdict
from dataclasses import dataclass
import sys
import unittest


@dataclass(frozen=True)
class Event:
    tick: int
    kind: str


@dataclass(frozen=True)
class Row:
    tick: int
    event: str
    before: str
    after: str
    verdict: str


PRIORITY = {"exit": 0, "fault": 1, "recover": 2, "sample": 3, "observation": 4}
FAULT_CASE = (Event(2, "sample"), Event(2, "fault"), Event(4, "sample"),
              Event(5, "recover"), Event(6, "sample"), Event(7, "exit"),
              Event(7, "sample"))
NORMAL_CASE = (Event(1, "sample"), Event(2, "sample"), Event(7, "exit"))


def run(events, *, initial="ready", end=8):
    if initial not in ("ready", "faulted"):
        raise ValueError("invalid synthetic initial state")
    if type(end) is not int or end < 2:
        raise ValueError("invalid synthetic window")
    groups = defaultdict(list)
    for e in events:
        if (type(e.tick) is not int or not 0 < e.tick < end or e.kind not in PRIORITY
            or e.kind in groups[e.tick]):
            raise ValueError("invalid or duplicate scheduled event")
        groups[e.tick].append(e.kind)
    state = initial
    rows = [Row(0, "start", "new", state, "start-evidence")]
    for tick, kinds in sorted(groups.items()):
        for kind in sorted(kinds, key=PRIORITY.get):
            before = state
            if state == "closed":
                verdict = "ignored-after-exit"
            elif kind == "exit":
                state, verdict = "closed", "explicit-exit"
            elif kind == "fault":
                state, verdict = "faulted", "paper-fault"
            elif kind == "recover":
                if "fault" in kinds:
                    verdict = "blocked-same-tick"
                elif state == "faulted":
                    state, verdict = "ready", "paper-recovery"
                else:
                    verdict = "not-in-fault"
            elif kind == "sample":
                verdict = "paper-record" if state == "ready" else "suppressed"
            else:
                verdict = "observation-only"
            rows.append(Row(tick, kind, before, state, verdict))
    if state != "closed":
        rows.append(Row(end, "end", state, "closed", "unplanned-terminal"))
    return tuple(rows)


def paper_signatures(rows):
    return tuple((r.tick, r.event, r.verdict) for r in rows)


class Checks(unittest.TestCase):
    def test_complete_timeline(self):
        self.assertEqual(paper_signatures(run(FAULT_CASE)), (
            (0, "start", "start-evidence"), (2, "fault", "paper-fault"),
            (2, "sample", "suppressed"), (4, "sample", "suppressed"),
            (5, "recover", "paper-recovery"), (6, "sample", "paper-record"),
            (7, "exit", "explicit-exit"), (7, "sample", "ignored-after-exit")))

    def test_order_independent_for_valid_handshake(self):
        self.assertEqual(run(FAULT_CASE), run(reversed(FAULT_CASE)))

    def test_fault_and_recover_tie_never_clears(self):
        rows = run((Event(1, "recover"), Event(1, "sample"), Event(1, "fault")))
        self.assertEqual([r.verdict for r in rows[1:]],
                         ["paper-fault", "blocked-same-tick", "suppressed",
                          "unplanned-terminal"])

    def test_clean_control_before_and_after(self):
        before = run(NORMAL_CASE)
        run(FAULT_CASE)
        after = run(NORMAL_CASE)
        self.assertEqual(before, after)
        self.assertEqual(sum(r.verdict == "paper-record" for r in after), 2)
        carried = run(NORMAL_CASE, initial="faulted")
        self.assertEqual(sum(r.verdict == "paper-record" for r in carried), 0)

    def test_exit_takes_priority_and_needs_own_receipt(self):
        rows = run((Event(3, "fault"), Event(3, "exit"), Event(4, "sample")))
        self.assertEqual([r.verdict for r in rows[1:]],
                         ["explicit-exit", "ignored-after-exit", "ignored-after-exit"])
        self.assertEqual(run(())[1].verdict, "unplanned-terminal")

    def test_invalid_axes_and_duplicate(self):
        for events in ((Event(0, "sample"),), (Event(8, "sample"),),
                       (Event(2, "sample"), Event(2, "sample")),
                       (Event(1, "unknown"),)):
            with self.assertRaises(ValueError):
                run(events)


def demo():
    for name, trace in (("control-before", run(NORMAL_CASE)), ("fault", run(FAULT_CASE)),
                        ("control-after", run(NORMAL_CASE)),
                        ("stale-setup-example", run(NORMAL_CASE, initial="faulted"))):
        print(name, paper_signatures(trace))


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        demo()
    else:
        raise SystemExit("pass no arguments or --test")
