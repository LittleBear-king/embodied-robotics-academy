import itertools
import unittest
from stop import run


class TestStop(unittest.TestCase):
    def test_independent_grid(self):
        count=0
        for deadline in range(1,7):
            for times in itertools.product(range(-1,deadline+2),repeat=3):
                events=[(t,'current',name) for t,name in zip(times,('ack','quiet','drained')) if t>=0]
                good=all(0<=t<=deadline for t in times)
                self.assertEqual(run(deadline,events),
                                 ('confirmed',max(times),True) if good else ('isolated',deadline,False))
                count+=1
        self.assertEqual(count,1989)

    def test_old_and_late(self):
        self.assertEqual(run(4,[(0,'old','quiet'),(0,'current','ack'),(1,'current','drained')]),
                         ('isolated',4,False))
        self.assertEqual(run(4,[(4,'current','ack'),(2,'current','quiet'),(4,'current','drained')]),
                         ('confirmed',4,True))
        self.assertEqual(run(4,[(5,'current','ack'),(1,'current','quiet'),(1,'current','drained')]),
                         ('isolated',4,False))

    def test_duplicate_does_not_extend(self):
        events=[(0,'current','ack'),(2,'current','quiet')]
        self.assertEqual(run(3,events),run(3,events*5))
        self.assertEqual(run(0,[(0,'current','ack'),(0,'current','quiet'),(0,'current','drained')]),
                         ('confirmed',0,True))
        self.assertEqual(run(0,[]),('isolated',0,False))

    def test_malformed(self):
        for d,es in ((True,[]),(-1,[]),(2,[(-1,'current','ack')]),(2,[(1,'current','other')])):
            with self.assertRaises(ValueError):
                run(d,es)
