import itertools
import unittest
from model import load, replay


class TimelineTests(unittest.TestCase):
    def test_modes(self):
        d = load()
        answers = []
        for events in d["modes"].values():
            answers.append(replay(d["contract"],[["paper-A",4,*event] for event in events]))
        self.assertEqual(answers, [
            ("known",{"ticks":{"sleep":3,"ready":2,"running":5},"probe":"running","letter":"R"}),
            ("known",{"ticks":{"sleep":3,"ready":5,"running":2},"probe":"ready","letter":"R"}),
        ])

    def test_tick_oracle(self):
        c = load()["contract"]
        for points, probe in itertools.product(itertools.combinations_with_replacement(range(10),5),range(10)):
            events = [["paper-A",4,at,step] for at,step in zip(points,("wake","dispatch","sleep","wake","dispatch"))]
            first_ready,first_run,second_sleep,second_ready,second_run = points
            units = []
            for tick in range(10):
                running = first_run <= tick < second_sleep or second_run <= tick
                waiting = first_ready <= tick < first_run or second_ready <= tick < second_run
                units.append("running" if running else "ready" if waiting else "sleep")
            expected = {"ticks":{key:units.count(key) for key in ("sleep","ready","running")},
                        "probe":units[probe],"letter":"S" if units[probe]=="sleep" else "R"}
            self.assertEqual(replay(dict(c,probe=probe),events),("known",expected))

    def test_absence_and_boundaries(self):
        c = load()["contract"]
        for events, complete, expected in [
            ([],False,"unknown"),
            ([["paper-A",3,2,"wake"]],True,"scope"),
            ([["paper-A",4,2,"dispatch"]],True,"transition"),
            ([["paper-A",4,2,"wake"],["paper-A",4,1,"dispatch"]],True,"time"),
            ([["paper-A",4,10,"wake"]],True,"time"),
            ([["paper-A",4,2,"wake"],["paper-A",4,2,"wake"]],True,"transition"),
        ]:
            self.assertEqual(replay(c,events,complete),(expected,None))
        trace = [["paper-A",4,x,y] for x,y in [(1,"wake"),(2,"dispatch"),(3,"preempt"),(4,"dispatch")]]
        self.assertEqual(replay(c,trace)[1], {"ticks":{"sleep":1,"ready":2,"running":7},"probe":"ready","letter":"R"})
