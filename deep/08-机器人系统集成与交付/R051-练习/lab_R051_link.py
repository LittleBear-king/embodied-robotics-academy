"""Offline synthetic event correlation; no logger, replay, service or I/O."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Key:
    device: str
    session: str
    source: str
    seq: int


@dataclass(frozen=True)
class Event:
    key: Key
    role: str
    reporter: str
    domain: str
    tick: int
    attempt: int=0


def verify(events):
    rows={}
    for e in events:
        if (e.role not in ("issued","observed") or not all((
            e.key.device,e.key.session,e.key.source,e.reporter,e.domain))
            or min(e.key.seq,e.tick,e.attempt)<0):
            raise ValueError("invalid event")
        roles=rows.setdefault((e.key,e.attempt),{})
        if e.role in roles:
            raise ValueError("duplicate role for one exact identity")
        roles[e.role]=e
    answer={}
    for key,pair in rows.items():
        a,b = (pair.get(r) for r in ("issued","observed"))
        if not a or not b:
            answer[key]=("partial",None)
        elif a.domain!=b.domain:
            answer[key]=("matched_not_timed",None)
        elif b.tick<a.tick:
            answer[key]=("negative_interval",None)
        else:
            answer[key]=("matched_timed",b.tick-a.tick)
    return answer


A=Key("paper-A","epoch-1","planner",7)
B=Key("paper-B","epoch-1","planner",7)
C=Key("paper-A","epoch-2","planner",7)
D=Key("paper-A","epoch-1","viewer",7)


class Tests(unittest.TestCase):
    def test_seven_ambiguity(self):
        a,b,c,d=(Event(k,"issued",k.source,"base-A",10) for k in (A,B,C,D))
        end=Event(A,"observed","view","base-A",15)
        got=verify([end,b,a,c,d])
        self.assertEqual(got[(A,0)],("matched_timed",5))
        self.assertEqual([got[(k,0)] for k in (B,C,D)],[("partial",None)]*3)
        self.assertEqual(len({x.key.seq for x in (a,b,c,d)}),1)

    def test_clock_gate_not_key(self):
        a=Event(A,"issued","planner","base-A",10)
        b=Event(A,"observed","view","base-B",1)
        self.assertEqual(verify([a,b])[(A,0)],("matched_not_timed",None))
        self.assertEqual(verify([a,Event(A,"observed","view","base-A",1)])[(A,0)],
                         ("negative_interval",None))

    def test_attempt_distinct(self):
        a=Event(A,"issued","planner","base-A",10)
        b=Event(A,"observed","view","base-A",11,1)
        self.assertEqual(list(verify([a,b]).values()),[("partial",None)]*2)

    def test_duplicate_and_invalid(self):
        a=Event(A,"issued","planner","base-A",10)
        with self.assertRaises(ValueError):
            verify([a,a])
        with self.assertRaises(ValueError):
            verify([Event(A,"issued","planner","",10)])

    def test_zero_interval(self):
        a=Event(A,"issued","planner","base-A",10)
        b=Event(A,"observed","view","base-A",10)
        self.assertEqual(verify([b,a])[(A,0)],("matched_timed",0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
