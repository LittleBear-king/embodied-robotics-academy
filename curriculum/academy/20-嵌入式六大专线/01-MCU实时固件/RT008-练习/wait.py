from collections import Counter
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Scenario:
    end: int = 20
    enroll: int = 2
    signal: int | None = 8
    timeout: int = 14
    resume_cost: int = 2
    work: int = 3
    competitor: tuple = (8, 9, 10, 11)


def replay(s, mode):
    if (mode not in ("spin","pulse","latched") or not 0<=s.enroll<=s.timeout<s.end
            or s.resume_cost<0 or s.work<=0
            or s.signal is not None and s.signal<0
            or any(not 0<=t<s.end for t in s.competitor)):
        raise ValueError("invalid scenario")
    # Producer is independent. Only the waiter and listed competitor share the core.
    accepted = (s.signal is not None and s.signal<=s.timeout and
                (mode in ("spin","latched") or s.signal>=s.enroll))
    visible = (s.signal if mode=="spin" else max(s.enroll,s.signal)) if accepted else None
    ready = visible if accepted else s.timeout
    start = ready
    if mode!="spin":
        while start in s.competitor:
            start+=1
    task_begin=start+(s.resume_cost if mode!="spin" else 0)
    states=[]
    for t in range(s.end):
        if t<ready:
            who=("spin" if mode=="spin" else "register" if t<s.enroll else "suspended")
        elif t<start:
            who="ready-queued"
        elif t<task_begin:
            who="resume"
        elif accepted and t<task_begin+s.work:
            who="work"
        else:
            who="idle"
        states.append(who)
    outcome=("event" if accepted else "lost-pulse" if mode=="pulse" and
             s.signal is not None and s.signal<s.enroll else "timeout")
    return outcome,ready,start,tuple(states)


class Tests(unittest.TestCase):
    def test_main(self):
        for mode,expected in (
             ("spin",("event",8,8,{"spin":8,"work":3,"idle":9})),
             ("latched",("event",8,12,{"register":2,"suspended":6,"ready-queued":4,
                                        "resume":2,"work":3,"idle":3})),
             ("pulse",("event",8,12,{"register":2,"suspended":6,"ready-queued":4,
                                      "resume":2,"work":3,"idle":3}))):
            status,r,d,trace=replay(Scenario(),mode)
            self.assertEqual((status,r,d,dict(Counter(trace))),expected)

    def test_lost_and_ties(self):
        self.assertEqual(replay(Scenario(signal=1),"pulse")[:3],("lost-pulse",14,14))
        self.assertEqual(replay(Scenario(signal=1),"latched")[:3],("event",2,2))
        self.assertEqual(replay(Scenario(signal=2),"pulse")[:3],("event",2,2))
        self.assertEqual(replay(Scenario(signal=14),"pulse")[:3],("event",14,14))
        self.assertEqual(replay(Scenario(signal=15),"pulse")[:3],("timeout",14,14))

    def test_visibility_and_validation(self):
        s=Scenario(end=15,signal=14,competitor=(14,))
        self.assertEqual(replay(s,"latched"),("event",14,15,
                                             ("register",)*2+("suspended",)*12+("ready-queued",)))
        with self.assertRaises(ValueError):
            replay(Scenario(end=14),"latched")
        with self.assertRaises(ValueError):
            replay(Scenario(),"unknown")


if __name__=="__main__":
    unittest.main(verbosity=2)
