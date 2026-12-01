"""Finite synthetic filtering and per-class bounds. Never emits system logs."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Event:
    ident: str
    tick: int
    kind: str


LEVEL = {"routine": 0, "fault": 1, "critical": 2}


def plan(events, floor=0, independent=True):
    used={}
    keep, filtered, limited = [], [], []
    seen=set()
    last=0
    for e in events:
        if e.kind not in LEVEL or e.ident in seen or e.tick<last:
            raise ValueError("invalid synthetic trace")
        seen.add(e.ident)
        last=e.tick
        if LEVEL[e.kind]<floor:
            filtered.append(e.ident)
            continue
        # One chance per key in each four-tick window; critical uses dedicated lane.
        key=e.tick//4, e.kind if independent else "all"
        if used.get(key,0)==1:
            limited.append(e.ident)
        else:
            used[key]=1
            keep.append(e.ident)
    return tuple(keep),tuple(filtered),tuple(limited)


SAMPLE=tuple(Event(i,t,k) for i,t,k in (
    ("a",0,"routine"),("b",0,"routine"),("c",1,"fault"),("d",1,"fault"),
    ("e",2,"critical"),("f",3,"critical"),("g",4,"routine"),
    ("h",4,"fault"),("i",4,"critical")
))


class Checks(unittest.TestCase):
    def test_distinct_budgets(self):
        self.assertEqual(plan(SAMPLE),(("a","c","e","g","h","i"),(),("b","d","f")))

    def test_global_allows_flood_to_hide_critical(self):
        self.assertEqual(plan(SAMPLE,independent=False)[0],("a","g"))
        self.assertNotIn("e",plan(SAMPLE,independent=False)[0])

    def test_floor_is_not_limiting(self):
        self.assertEqual(plan(SAMPLE,1),(("c","e","h","i"),("a","b","g"),("d","f")))

    def test_reserved_does_not_preserve_every_critical(self):
        self.assertIn("e",plan(SAMPLE)[0])
        self.assertIn("f",plan(SAMPLE)[2])

    def test_conservation_and_window(self):
        for n in range(3):
            for isolated in (False,True):
                groups=plan(SAMPLE,n,isolated)
                self.assertCountEqual(sum(groups,()),tuple(e.ident for e in SAMPLE))
        self.assertEqual(plan((Event("a",3,"fault"),Event("b",4,"fault")))[0],("a","b"))

    def test_invalid(self):
        for events in (SAMPLE+(SAMPLE[-1],), (Event("x",0,"alien"),),
                       (Event("x",-1,"fault"),)):
            with self.assertRaises(ValueError):
                plan(events)


if __name__=="__main__":
    unittest.main(verbosity=2)
