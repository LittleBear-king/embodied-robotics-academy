"""Path audit for synthetic tables, not an electrical simulation."""
from collections import deque
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Edge:
    src: str
    dst: str
    condition: str  # ON, OFF, UNKNOWN; refers to one whole mode
    note: str

def classify(nodes, sources, goal, edges):
    if not nodes or not sources or not sources <= nodes or goal not in nodes or goal in sources:
        raise ValueError("invalid topology")
    for e in edges:
        if (e.src not in nodes or e.dst not in nodes or
            e.condition not in {"ON","OFF","UNKNOWN"} or not e.note.strip()):
            raise ValueError("invalid edge")
    def path(permitted):
        todo=deque((s,(s,)) for s in sorted(sources))
        visited=set(sources)
        while todo:
            v,p=todo.popleft()
            if v==goal: return p
            for w in sorted({e.dst for e in edges if e.src==v and e.condition in permitted}):
                if w not in visited:
                    visited.add(w)
                    todo.append((w,p+(w,)))
        return ()
    k=path({"ON"})
    if k: return "CANDIDATE",k
    p=path({"ON","UNKNOWN"})
    return ("BOUNDARY_UNKNOWN",p) if p else ("NO_PATH_IN_MODEL",())

N={"live","pin","sleep","alt"}
base=[Edge("live","pin","ON","synthetic driven high"),
      Edge("pin","sleep","UNKNOWN","Ioff or equivalent evidence missing"),
      Edge("pin","alt","OFF","independent off guarantee for this mode")]
class Cases(unittest.TestCase):
    def test_same_topology_three_decisions(self):
        for flag,want in (("ON","CANDIDATE"),("OFF","NO_PATH_IN_MODEL"),
                          ("UNKNOWN","BOUNDARY_UNKNOWN")):
            lines=base[:1]+[Edge("pin","sleep",flag,"synthetic mode")]+base[2:]
            self.assertEqual(classify(N,{"live"},"sleep",lines)[0],want)
    def test_direction_cycle_and_extra_source(self):
        opposite=base[:1]+[Edge("sleep","pin","ON","opposite direction"),
                         Edge("pin","live","ON","cycle"),
                         Edge("alt","sleep","ON","second source")]
        self.assertEqual(classify(N,{"live"},"sleep",opposite),("NO_PATH_IN_MODEL",()))
        self.assertEqual(classify(N,{"live","alt"},"sleep",opposite),
                         ("CANDIDATE",("alt","sleep")))
        self.assertEqual(classify(N,{"live"},"sleep",base),
                         ("BOUNDARY_UNKNOWN",("live","pin","sleep")))
    def test_reject_bad_input(self):
        for e in [Edge("x","sleep","ON","unknown node"),
                  Edge("live","sleep","MAYBE","unknown state"),
                  Edge("live","sleep","ON"," ")]:
            with self.assertRaises(ValueError): classify(N,{"live"},"sleep",[e])

if __name__=="__main__":
    unittest.main()
