from itertools import combinations
import unittest


def schedules():
    for at in combinations(range(6),3):
        yield ''.join('A' if i in at else 'B' for i in range(6))


def replay(order, *, policy="open", initial=0, source=("a","b")):
    if (len(order)!=6 or order.count("A")!=3 or order.count("B")!=3
            or len(source)!=2 or not all(source) or type(initial) is not int
            or policy not in ("open","exclusive","commit-delta")):
        raise ValueError("outside exercise contract")
    counts={"A":0,"B":0}
    local={}
    shared=initial
    live=set()
    trace=[]
    for frame in order:
        phase=counts[frame]
        counts[frame]+=1
        if phase==0:
            if policy=="exclusive" and live:
                return "excluded-overlap",shared,tuple(trace)
            live.add(frame)
            local[frame]=shared
        elif phase==1:
            local[frame]+=1
        else:
            shared=shared+1 if policy=="commit-delta" else local[frame]
            live.remove(frame)
        trace.append((frame,("read","derive","commit")[phase],shared,local[frame]))
    return ("consistent" if shared==initial+2 else "lost-update"),shared,tuple(trace)


class Tests(unittest.TestCase):
    def test_serial_and_overlap(self):
        self.assertEqual(replay("AAABBB")[:2],("consistent",2))
        self.assertEqual(replay("AABBAB")[:2],("lost-update",1))
        self.assertEqual(replay("AABBAB",initial=10,source=("same","same"))[:2],
                         ("lost-update",11))

    def test_guards(self):
        self.assertEqual(replay("AABBAB",policy="exclusive")[:2],("excluded-overlap",0))
        self.assertEqual(replay("BBBAAA",policy="exclusive")[:2],("consistent",2))
        with self.assertRaises(ValueError):
            replay("ABABAC")

    def test_all_interleavings(self):
        out=[replay(seq)[0] for seq in schedules()]
        self.assertEqual((out.count("consistent"),out.count("lost-update")),(2,18))
        self.assertTrue(all(replay(seq,policy="commit-delta")[1]==2 for seq in schedules()))


if __name__=="__main__":
    unittest.main(verbosity=2)
