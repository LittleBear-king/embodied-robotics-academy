"""Paper-only recovery ledger. It never performs external effects."""
from dataclasses import dataclass, replace
import unittest

@dataclass(frozen=True)
class Ledger:
    serial: int
    replay: str
    phase: str = "PENDING"
    attempts: int = 0
    ready: int = 0
    last: int = -1

def tick(x, event, now, cap=3):
    if (type(now) is not int or now < 0 or now < x.last or
        type(cap) is not int or cap < 1):
        raise ValueError("bad time or limit")
    if event not in {"POWER_BAD","BOOT","RUN","ACK","NACK_NO_EFFECT","UNCERTAIN"}:
        raise ValueError("unknown event")
    if (type(x.serial) is not int or x.serial < 1 or x.replay not in {"PURE","DEDUP","UNSAFE"} or
        x.phase not in {"PENDING","IN_FLIGHT","DONE","BLOCKED"} or
        type(x.attempts) is not int or x.attempts<0 or type(x.ready) is not int or x.ready<0):
        raise ValueError("bad ledger")
    x=replace(x,last=now)
    if event=="POWER_BAD":
        return x,"NO_ACTION"
    if event=="ACK" and x.phase=="IN_FLIGHT":
        return replace(x,phase="DONE"),"COMMITTED"
    if event in {"BOOT","NACK_NO_EFFECT","UNCERTAIN"} and x.phase=="IN_FLIGHT":
        if x.replay=="UNSAFE" and event!="NACK_NO_EFFECT":
            return replace(x,phase="BLOCKED"),"RECONCILE"
        return replace(x,phase="PENDING"),"RETAIN"
    if event!="RUN" or x.phase!="PENDING":
        return x,"NO_ACTION"
    if now<x.ready:
        return x,"BACKOFF"
    if x.attempts>=cap:
        return replace(x,phase="BLOCKED"),"LIMIT"
    n=x.attempts+1
    return replace(x,phase="IN_FLIGHT",attempts=n,ready=now+2**(n-1)),("PAPER_SEND",x.serial,n)

class TestRecovery(unittest.TestCase):
    def test_retry_and_limit(self):
        x=Ledger(17,"DEDUP")
        for n,now in enumerate((0,1,3),1):
            x,a=tick(x,"RUN",now)
            self.assertEqual(a,("PAPER_SEND",17,n))
            x,_=tick(x,"POWER_BAD",now)
            x,_=tick(x,"BOOT",now)
            x,a=tick(x,"RUN",now)
            self.assertEqual(a,"BACKOFF")
        x,a=tick(x,"RUN",7)
        self.assertEqual((x.phase,x.attempts,a),("BLOCKED",3,"LIMIT"))
    def test_unsafe_and_confirmed_no_effect(self):
        x,_=tick(Ledger(23,"UNSAFE"),"RUN",0)
        self.assertEqual(tick(x,"BOOT",1)[1],"RECONCILE")
        y,_=tick(x,"NACK_NO_EFFECT",1)
        self.assertEqual(tick(y,"RUN",1)[1],("PAPER_SEND",23,2))
        y,_=tick(x,"ACK",1)
        self.assertEqual(tick(y,"RUN",10)[1],"NO_ACTION")
    def test_errors_and_boundaries(self):
        x,_=tick(Ledger(1,"PURE"),"RUN",4)
        for event,time in [("UNKNOWN",4),("BOOT",3),("RUN",True)]:
            with self.assertRaises(ValueError): tick(x,event,time)
        self.assertEqual(tick(x,"POWER_BAD",5)[0].attempts,1)

if __name__=="__main__": unittest.main()
