from dataclasses import dataclass, replace
from itertools import permutations
import json
import sys
import unittest


OPS = ("enter", "borrow", "convert", "return", "exit", "quiet", "reuse")


@dataclass(frozen=True)
class Slot:
    generation: int = 1
    entered: bool = False
    entered_worker: bool = False
    converted: bool = False
    returned: bool = False
    exited: bool = False
    quiet: bool = False


def step(s, event):
    op, slot, g = event
    if slot != "A" or g != s.generation:
        return s, False
    if op == "enter" and not s.entered:
        return replace(s, entered=True), True
    if op == "borrow" and s.entered and not s.exited and not s.entered_worker:
        return replace(s, entered_worker=True), True
    if op == "convert" and s.entered_worker and not s.converted:
        return replace(s, converted=True), True
    if op == "return" and s.converted and not s.returned:
        return replace(s, returned=True), True
    if op == "exit" and s.entered_worker and not s.exited:
        return replace(s, exited=True), True
    if op == "quiet" and s.entered and not s.quiet:
        return replace(s, quiet=True), True
    if op == "reuse" and s.exited and s.quiet and s.returned:
        return Slot(generation=g+1), True
    return s, False


def ledger(events):
    # Order constraints expressed as predecessor sets, rather than gate fields.
    deps = {"enter": set(), "borrow": {"enter"}, "convert": {"borrow"},
            "return": {"convert"}, "exit": {"borrow"}, "quiet": {"enter"},
            "reuse": {"enter", "borrow", "convert", "return", "exit", "quiet"}}
    committed = {}
    g = 1
    out = []
    for op, slot, given in events:
        done = committed.setdefault(g, set())
        ok = (slot == "A" and g == given and op in deps
              and op not in done and deps[op] <= done)
        if ok:
            done.add(op)
            if op == "reuse":
                g += 1
        out.append(ok)
    return out, g


def run(events):
    state = Slot()
    log = []
    for event in events:
        state, ok = step(state, event)
        log.append(ok)
    return log, state.generation


def ev(op, generation=1, slot="A"):
    return op, slot, generation


def report():
    names = [ev(op) for op in ("enter", "borrow", "exit", "quiet", "reuse", "convert")]
    names += [ev("return", 1, "B"), ev("return", 0), ev("reuse"), ev("return"),
              ev("reuse"), ev("return"), ev("enter", 2)]
    decisions, g = run(names)
    return dict(events=names, accepted=decisions, generation=g)


class Tests(unittest.TestCase):
    def test_witness(self):
        r = report()
        self.assertEqual(r["accepted"], [True, True, True, True, False, True, False,
                                         False, False, True, True, False, True])
        self.assertEqual(r["generation"], 2)

    def test_grid(self):
        count = 0
        for order in permutations(OPS):
            basic = [ev(op) for op in order]
            for seq in (basic, basic+[ev("reuse", 0), ev("reuse"), ev("enter", 2)]):
                self.assertEqual(run(seq), ledger(seq))
                count += 1
        self.assertEqual(count, 10080)

    def test_reject_is_readonly(self):
        s = Slot()
        self.assertEqual(step(s, ev("reuse")), (s, False))
        self.assertEqual(step(s, ev("enter", 2)), (s, False))
        self.assertEqual(step(s, ev("enter", 1, "B")), (s, False))
        self.assertEqual(step(s, ev("unknown")), (s, False))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
