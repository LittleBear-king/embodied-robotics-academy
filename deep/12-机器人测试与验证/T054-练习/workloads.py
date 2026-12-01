"""Synthetic FIFO queue table. Nothing is scheduled or run on a real workload."""
from collections import deque
from fractions import Fraction
import sys
import unittest


PERIODIC=(1,0,1,0,1,0,1,0,1,0,1,0)
BURST=(3,0,0,0,0,0,3,0,0,0,0,0)
LATE_BURST=(0,0,0,0,0,0,0,0,0,0,3,3)


def simulate(arrivals, service=1):
    if type(service) is not int or service<=0 or not arrivals or any(
            type(x) is not int or x<0 for x in arrivals):
        raise ValueError("invalid fixture")
    waits=[]
    backlog=[]
    queue=deque()
    for tick,n in enumerate(arrivals):
        queue.extend([tick]*n)
        for _ in range(min(service,len(queue))):
            waits.append(tick-queue.popleft())
        backlog.append(len(queue))
    return tuple(waits),tuple(backlog),tuple(queue)


def backlog_oracle(arrivals, service=1):
    # Independent suffix sums: the residual equals the greatest positive
    # arrival excess on a suffix ending at this service tick.
    return tuple(max([0]+[sum(arrivals[j:i+1])-service*(i-j+1)
                          for j in range(i+1)]) for i in range(len(arrivals)))


def report(arrivals):
    waits,backlog,pending=simulate(arrivals)
    return {"arrived":sum(arrivals),"done":len(waits),"pending":len(pending),
            "arrivals_per_slot":Fraction(sum(arrivals),len(arrivals)),
            "done_per_slot":Fraction(len(waits),len(arrivals)),
            "complete_only_max_wait":max(waits) if waits else None,
            "known_wait_gt_1":sum(x>1 for x in waits),
            "backlog":backlog}


class Checks(unittest.TestCase):
    def test_exact_periodic_and_burst(self):
        a,b=report(PERIODIC),report(BURST)
        for x in (a,b):
            self.assertEqual((x["arrivals_per_slot"],x["done_per_slot"],x["pending"]),
                             (Fraction(1,2),Fraction(1,2),0))
        self.assertEqual(simulate(PERIODIC)[0],(0,)*6)
        self.assertEqual(simulate(BURST)[0],(0,1,2,0,1,2))
        self.assertEqual(b["known_wait_gt_1"],2)
        self.assertEqual(b["backlog"][0:3],(2,1,0))

    def test_backlog_has_independent_oracle(self):
        for sequence in (PERIODIC,BURST,LATE_BURST,(0,1,1,5,0,0,8)):
            for service in (1,2,4):
                _,q,_=simulate(sequence,service)
                self.assertEqual(q,backlog_oracle(sequence,service))

    def test_late_window_and_tail(self):
        a=report(LATE_BURST)
        self.assertEqual((a["arrived"],a["done"],a["pending"]),(6,2,4))
        later=report(LATE_BURST+(0,)*4)
        self.assertEqual(later["pending"],0)
        self.assertEqual(later["done"],6)
        self.assertEqual(later["complete_only_max_wait"],4)

    def test_wait_area_and_capacity(self):
        for sequence in (PERIODIC,BURST,LATE_BURST+(0,)*4):
            waits,backlog,pending=simulate(sequence)
            self.assertFalse(pending)
            self.assertEqual(sum(waits),sum(backlog))
        self.assertEqual(simulate(BURST,2)[1][:3],(1,0,0))
        self.assertEqual(max(simulate(BURST,3)[0]),0)

    def test_receive_overlap_and_delayed_drain(self):
        close=(3,3,0,0,0,0,0,0,0,0,0,0)
        self.assertEqual(simulate(close)[1][:3],(2,4,3))
        self.assertEqual(report(close)["done_per_slot"],Fraction(1,2))
        two_more = LATE_BURST+(1,1,0,0,0,0)
        self.assertEqual(simulate(two_more)[1][11:14],(4,4,4))
        self.assertEqual(simulate(two_more)[1][-1],0)

    def test_error_and_conservation(self):
        for q in ((), (-1,), (True,)):
            with self.assertRaises(ValueError): simulate(q)
        for q in (PERIODIC,BURST,LATE_BURST):
            for k in range(1,len(q)+1):
                waits,_,pending=simulate(q[:k])
                self.assertEqual(sum(q[:k]),len(waits)+len(pending))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for name,q in (("periodic",PERIODIC),("burst",BURST),("late burst",LATE_BURST)):
            print(name,report(q))
    else:
        sys.exit("use --test or no argument")
