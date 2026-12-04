from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Row:
    status: str
    pending: int
    peak: int
    overflow: int
    overflow_truncated: bool


def replay(capacity, limit, steps, *, reset_scope="single-session"):
    if reset_scope!="single-session" or any(type(x) is not int or x<1 for x in (capacity,limit)):
        raise ValueError("invalid scope or capacity")
    pending=peak=overflow=0
    truncated=False
    out=[]
    for op in steps:
        if op=="arrive":
            if pending<capacity:
                pending+=1
                peak=max(peak,pending)
                label="accepted"
            else:
                label="dropped"
                if overflow<limit:
                    overflow+=1
                else:
                    truncated=True
        elif op=="serve":
            label="empty" if pending==0 else "served"
            pending-=label=="served"
        else:
            raise ValueError("unknown operation")
        out.append(Row(label,pending,peak,overflow,truncated))
    return tuple(out)


def observed_loss(lo, hi, limit, *, complete, same_session):
    if not complete or not same_session:
        return None
    if lo is None or hi is None:
        return None
    if (type(limit) is not int or limit<1 or not 0<=lo.overflow<=hi.overflow<=limit
            or (lo.overflow_truncated and not hi.overflow_truncated)
            or any(row.overflow_truncated and row.overflow!=limit for row in (lo,hi))):
        raise ValueError("inconsistent observation")
    if not hi.overflow_truncated:
        return hi.overflow-lo.overflow,hi.overflow-lo.overflow
    return (0 if lo.overflow_truncated else limit-lo.overflow+1),None


class Tests(unittest.TestCase):
    def test_saturation_and_no_wrap(self):
        r=replay(2,3,["arrive"]*6+["serve"]*3)
        self.assertEqual(r[4],Row("dropped",2,2,3,False))
        self.assertEqual(r[5],Row("dropped",2,2,3,True))
        self.assertEqual(r[-1],Row("empty",0,2,3,True))

    def test_delta(self):
        r=replay(1,2,["arrive"]*6)
        q=lambda a,b:observed_loss(a,b,2,complete=True,same_session=True)
        self.assertEqual(q(r[0],r[2]),(2,2))
        self.assertEqual(q(r[1],r[3]),(2,None))
        self.assertEqual(q(r[3],r[5]),(0,None))
        self.assertIsNone(observed_loss(r[0],r[-1],2,complete=True,same_session=False))
        self.assertIsNone(observed_loss(r[0],r[-1],2,complete=False,same_session=True))

    def test_impossible_endpoint(self):
        with self.assertRaises(ValueError):
            observed_loss(Row("accepted",1,1,0,False),Row("dropped",1,1,1,True),3,
                          complete=True,same_session=True)

    def test_validation(self):
        for bad in (0,-1,True):
            with self.assertRaises(ValueError):
                replay(bad,3,["serve"])
        with self.assertRaises(ValueError):
            replay(1,1,["reset"])


if __name__=="__main__":
    unittest.main(verbosity=2)
