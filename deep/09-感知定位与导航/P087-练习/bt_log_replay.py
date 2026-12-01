"""Read frozen synthetic navigation-leaf records, never execute them."""
from dataclasses import dataclass
import sys
import unittest


@dataclass(frozen=True)
class Event:
    tick: int
    goal: str
    map_rev: str
    observation: str
    next_map: str = ""


def replay(events, budget=2):
    if type(budget) is not int or budget < 0:
        raise ValueError("invalid budget")
    live_map, last, terminal = "m1", -1, False
    rows = []
    kinds = {"transient", "stale", "disconnected", "map_revised", "path_verified"}
    for e in events:
        if (terminal or e.tick <= last or e.observation not in kinds
            or (bool(e.next_map) != (e.observation == "map_revised"))
            or e.next_map == e.map_rev):
            raise ValueError("invalid frozen log sequence")
        last = e.tick
        if e.goal != "goal1" or e.map_rev != live_map:
            status, reason = "WAIT", "context_mismatch"
        elif e.observation == "stale":
            status, reason = "WAIT", "stale_input"
        elif e.observation in {"transient", "map_revised"} and budget > 0:
            budget -= 1
            if e.observation == "map_revised":
                live_map = e.next_map
                status, reason = "REPLAN", "verified_map_revision"
            else:
                status, reason = "RETRY", "transient_input"
        elif e.observation in {"transient", "map_revised"}:
            status, reason, terminal = "FAILURE", "attempt_budget_exhausted", True
        elif e.observation == "disconnected":
            status, reason, terminal = "FAILURE", "confirmed_disconnected", True
        else:
            status, reason, terminal = "SUCCESS", "path_evidence_only", True
        rows.append((e.tick, e.observation, status, reason, budget, live_map))
    return tuple(rows), rows[-1][3] if terminal else "open_log_no_terminal_outcome"


def fixture(*kinds, rev="m1"):
    return tuple(Event(i,"goal1",rev,k) for i,k in enumerate(kinds))


class Test(unittest.TestCase):
    def test_transient_budget_and_exact_exit(self):
        rows, terminal = replay(fixture("transient", "transient", "transient"))
        self.assertEqual(tuple((r[2],r[4]) for r in rows), (("RETRY",1),("RETRY",0),("FAILURE",0)))
        self.assertEqual(terminal, "attempt_budget_exhausted")

    def test_stale_and_confirmed_disconnection_are_not_same(self):
        self.assertEqual(replay(fixture("stale")), (
            ((0,"stale","WAIT","stale_input",2,"m1"),), "open_log_no_terminal_outcome"))
        self.assertEqual(replay(fixture("disconnected")), (
            ((0,"disconnected","FAILURE","confirmed_disconnected",2,"m1"),), "confirmed_disconnected"))

    def test_map_change_replan_and_old_path_nonterminal(self):
        sample = (Event(0,"goal1","m1","map_revised","m2"),
                  Event(1,"goal1","m1","path_verified"),
                  Event(2,"goal1","m2","path_verified"))
        self.assertEqual(replay(sample), (
            ((0,"map_revised","REPLAN","verified_map_revision",1,"m2"),
             (1,"path_verified","WAIT","context_mismatch",1,"m2"),
             (2,"path_verified","SUCCESS","path_evidence_only",1,"m2")), "path_evidence_only"))

    def test_bad_contract_is_not_failure_or_implicit_reset(self):
        for invalid in ((Event(0,"goal1","m1","RESET"),),
                        (Event(0,"goal1","m1","map_revised"),),
                        (Event(0,"goal1","m1","stale"),)*2,
                        fixture("disconnected","stale")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                replay(invalid)
        self.assertEqual(replay((Event(0,"another-goal","m1","path_verified"),))[0][0][2],
                         "WAIT")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif not sys.argv[1:]:
        for name, f in (("transient", fixture("transient","transient","transient")),
                        ("stale",fixture("stale")), ("blocked",fixture("disconnected")),
                        ("new-map",(Event(0,"goal1","m1","map_revised","m2"),
                                    Event(1,"goal1","m1","path_verified"),
                                    Event(2,"goal1","m2","path_verified")))):
            print(name, *replay(f), sep="\n")
    else:
        raise SystemExit("usage: bt_log_replay.py [--test]")
