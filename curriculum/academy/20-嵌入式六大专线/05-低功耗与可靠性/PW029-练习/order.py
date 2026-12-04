"""Synthetic precedence and cut-off predicates. No device operations."""
from dataclasses import dataclass
from collections import deque
import unittest

@dataclass(frozen=True)
class Action:
    name: str
    after: tuple = ()
    forbidden_after: tuple = ()
    evidence: str = "YES"

def plan(steps):
    table={s.name:s for s in steps}
    if not table or len(table)!=len(steps) or any(not n for n in table):
        raise ValueError("empty or duplicate action")
    for s in steps:
        if ((set(s.after)|set(s.forbidden_after))-table.keys() or
            s.evidence not in {"YES","UNKNOWN","NO"}):
            raise ValueError("unlisted action or evidence")
    reachable=set()
    while True:
        nxt=reachable|{n for n,s in table.items() if set(s.after)<=reachable}
        if nxt==reachable: break
        reachable=nxt
    if reachable!=set(table): return "DEPENDENCY_CYCLE",()
    def search(allowed):
        todo=deque([(frozenset(),())])
        seen={frozenset()}
        while todo:
            done,history=todo.popleft()
            if len(done)==len(table): return history
            for n,s in sorted(table.items()):
                if (n not in done and s.evidence in allowed and set(s.after)<=done and
                        not set(s.forbidden_after)&done):
                    new=done|{n}
                    if new not in seen:
                        seen.add(new)
                        todo.append((new,history+(n,)))
        return ()
    confirmed=search({"YES"})
    if confirmed: return "PLAN",confirmed
    possible=search({"YES","UNKNOWN"})
    return ("EVIDENCE_GAP",possible) if possible else ("BLOCKED",())

class TestSchedule(unittest.TestCase):
    def test_search_past_a_trap(self):
        steps=[Action("a_cut"),Action("z_ack",forbidden_after=("a_cut",)),
               Action("power",after=("a_cut","z_ack"))]
        self.assertEqual(plan(steps),("PLAN",("z_ack","a_cut","power")))
        steps[1]=Action("z_ack",forbidden_after=("a_cut",),evidence="UNKNOWN")
        self.assertEqual(plan(steps),("EVIDENCE_GAP",("z_ack","a_cut","power")))
    def test_explicit_blocks_and_cycle(self):
        self.assertEqual(plan([Action("a",("b",)),Action("b",("a",))]),
                         ("DEPENDENCY_CYCLE",()))
        self.assertEqual(plan([Action("a",("b",),("b",)),Action("b")]),("BLOCKED",()))
        self.assertEqual(plan([Action("a",evidence="NO")]),("BLOCKED",()))
    def test_malformed(self):
        for rows in ([],[Action("a"),Action("a")],[Action("a",("missing",))],
                     [Action("a",evidence="YES?")]):
            with self.assertRaises(ValueError): plan(rows)
if __name__=="__main__":
    unittest.main()
