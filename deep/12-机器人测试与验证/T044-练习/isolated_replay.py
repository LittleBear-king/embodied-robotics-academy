"""Deterministic in-memory fixture. No network, real processes, or devices."""
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Frame:
    tick: int
    session: str
    key: str | None


@dataclass(frozen=True)
class Plan:
    source: str = "fixture-v1"
    sink: str = "report-only"
    field: str = "key"
    session: str = "duck-a"
    start: int = 2
    stop: int = 4
    budget: int = 2
    abort_at: int | None = None


def fixture():
    return tuple(Frame(t, s, f"{s}:{t}") for t in range(6) for s in ("duck-a", "duck-b"))


def classify(frame):
    return "missing synthetic key" if frame.key is None else "complete fixture record"


def replay(plan, original):
    if (plan.source, plan.sink, plan.field) != ("fixture-v1", "report-only", "key"):
        raise ValueError("outside teaching scope")
    if plan.session not in ("duck-a", "duck-b"):
        raise ValueError("unknown session")
    fields = (plan.start, plan.stop, plan.budget)
    if any(type(x) is not int for x in fields) or not 0 <= plan.start < plan.stop <= 6:
        raise ValueError("invalid teaching window")
    if not 0 <= plan.budget <= 2:
        raise ValueError("invalid budget")
    if plan.abort_at is not None and (type(plan.abort_at) is not int or not 0 <= plan.abort_at <= 6):
        raise ValueError("invalid abort tick")
    if original != fixture():
        raise ValueError("not the sealed synthetic baseline")
    remaining = plan.budget
    changed = []
    output = []
    for f in original:
        eligible = f.session == plan.session and plan.start <= f.tick < plan.stop
        before_abort = plan.abort_at is None or f.tick < plan.abort_at
        if eligible and before_abort and remaining:
            remaining -= 1
            changed.append((f.tick, f.session))
            f = replace(f, key=None)
        output.append((f.tick, f.session, classify(f)))
    return tuple(output), tuple(changed)


class Checks(unittest.TestCase):
    def test_window_and_scope(self):
        base = fixture()
        report, changed = replay(Plan(), base)
        self.assertEqual(changed, ((2, "duck-a"), (3, "duck-a")))
        expected = tuple((f.tick, f.session, "missing synthetic key"
                          if f.session == "duck-a" and f.tick in (2, 3)
                          else "complete fixture record") for f in base)
        self.assertEqual(report, expected)
        self.assertEqual(base, fixture())

    def test_exclusive_end_without_budget_masking(self):
        self.assertEqual(replay(Plan(start=2, stop=3, budget=2), fixture())[1],
                         ((2, "duck-a"),))
        self.assertEqual(replay(Plan(start=2, stop=3, budget=2, session="duck-b"), fixture())[1],
                         ((2, "duck-b"),))

    def test_hard_budget_and_abort(self):
        self.assertEqual(replay(Plan(stop=6, budget=1), fixture())[1], ((2, "duck-a"),))
        self.assertEqual(replay(Plan(abort_at=3), fixture())[1], ((2, "duck-a"),))
        self.assertEqual(replay(Plan(abort_at=2), fixture())[1], ())

    def test_reset_next_run(self):
        base = fixture()
        before = replay(Plan(budget=0), base)
        changed = replay(Plan(), base)
        self.assertNotEqual(changed, before)
        self.assertEqual(replay(Plan(budget=0), base), before)
        self.assertEqual(replay(Plan(), base), changed)

    def test_sandbox_validation(self):
        for p in (Plan(sink="other"), Plan(field="status"), Plan(source="unsealed"),
                  Plan(session="duck-c"), Plan(start=4), Plan(budget=True),
                  Plan(stop=7), Plan(budget=3), Plan(abort_at=-1)):
            with self.assertRaises(ValueError):
                replay(p, fixture())

    def test_wrong_order_or_value_rejected(self):
        base = fixture()
        with self.assertRaises(ValueError):
            replay(Plan(), base[::-1])
        with self.assertRaises(ValueError):
            replay(Plan(), (replace(base[0], key=None), *base[1:]))

    def test_shadow_noop_injector_not_sensitivity_evidence(self):
        baseline = replay(Plan(budget=0), fixture())[0]
        modified = replay(Plan(), fixture())[0]
        self.assertEqual(sum(a != b for a, b in zip(baseline, modified)), 2)


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 1:
        print("baseline", replay(Plan(budget=0), fixture()))
        print("normal window", replay(Plan(), fixture()))
        print("abort at tick 3", replay(Plan(abort_at=3), fixture()))
    else:
        sys.exit("use --test or no argument")
