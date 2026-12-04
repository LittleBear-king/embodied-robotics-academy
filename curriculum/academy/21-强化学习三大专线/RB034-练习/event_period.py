from dataclasses import dataclass, replace
from itertools import combinations
import unittest
import sys

@dataclass(frozen=True)
class Event:
    seq:int
    sample:int
    arrival:int
    value:int=1
    epoch:int=2
    unit:str="paper-intent"
    version:str="event-paper-v1"

BASE=(Event(1,0,0),Event(2,1,1),Event(3,2,2),
      Event(4,5,5),Event(5,6,6),Event(6,2,9),Event(7,10,14))

def replay(events,mode="EVENT",end=12):
    if (mode not in ("EVENT","PERIODIC") or type(end) is not int or end<0
            or any(any(type(v) is not int for v in (x.seq,x.sample,x.arrival,x.value,x.epoch))
                   or x.seq<0 or not 0<=x.sample<=x.arrival for x in events)
            or len({x.seq for x in events})!=len(events)):
        return "INVALID",(),()
    out={}
    updates=[]
    pending=None
    last=None
    for tick in range(end+1):
        for x in sorted((e for e in events if e.arrival==tick),
                        key=lambda e:(e.sample,e.seq)):
            if x.version!="event-paper-v1" or x.unit!="paper-intent" or x.epoch!=2:
                out[x.seq]=("CONTRACT",tick)
            elif tick-x.sample>4:
                out[x.seq]=("STALE_ARRIVAL",tick)
            elif pending is not None and (x.sample,x.seq)<(pending.sample,pending.seq):
                out[x.seq]=("SUPERSEDED",tick)
            else:
                if pending is not None:
                    out[pending.seq]=("SUPERSEDED",tick)
                pending=x
        if pending is not None and (
            (mode=="EVENT" and (last is None or tick-last>=3))
            or (mode=="PERIODIC" and tick%3==0)
        ):
            x,pending=pending,None
            if tick-x.sample>4:
                out[x.seq]=("STALE_ADOPTION",tick)
            else:
                updates.append((tick,x.seq,tick-x.sample,x.value))
                out[x.seq]=("ADOPTED",tick)
                last=tick
    if pending is not None:
        out[pending.seq]=("PENDING",end)
    for x in events:
        if x.arrival>end:
            out[x.seq]=("FUTURE",end)
    return "VALID",tuple(updates),tuple(sorted(out.items()))

class Checks(unittest.TestCase):
    def test_modes(self):
        a,b=replay(BASE),replay(BASE,"PERIODIC")
        self.assertEqual(tuple((t,s) for t,s,*_ in a[1]),((0,1),(3,3),(6,5)))
        self.assertEqual(a[1],b[1])
        shifted=(Event(1,1,1),Event(2,5,5),Event(3,10,10))
        self.assertEqual([t for t,*_ in replay(shifted)[1]],[1,5,10])
        self.assertEqual([t for t,*_ in replay(shifted,"PERIODIC")[1]],[3,6,12])

    def test_expiry(self):
        e=(Event(1,0,0),Event(2,0,3))
        self.assertEqual(replay(e)[2][-1],(2,("ADOPTED",3)))
        late=(Event(1,3,3),Event(2,0,4))
        self.assertEqual(replay(late)[2][-1],(2,("STALE_ADOPTION",6)))
        self.assertEqual(dict(replay(BASE)[2])[6],("STALE_ARRIVAL",9))
        self.assertEqual(dict(replay(BASE)[2])[7],("FUTURE",12))

    def test_ties_and_prefix(self):
        e=(Event(1,0,1),Event(2,1,1),Event(3,1,1))
        self.assertEqual(replay(e),replay(e[::-1]))
        self.assertEqual(replay(e)[1],((1,3,0,1),))
        self.assertEqual(replay(BASE,"EVENT",2)[2][2],(3,("PENDING",2)))

    def test_invalid(self):
        self.assertEqual(replay(BASE+(BASE[0],))[0],"INVALID")
        for kw in (dict(epoch=1),dict(unit="other"),dict(version="old")):
            self.assertEqual(replay((replace(BASE[0],**kw),))[2],((1,("CONTRACT",0)),))
        self.assertEqual(replay((replace(BASE[0],sample=1),))[0],"INVALID")

    def test_no_duplicates_and_conservation(self):
        for mode in ("EVENT","PERIODIC"):
            _,u,led=replay(BASE,mode)
            self.assertEqual(tuple(k for k,_ in led),tuple(x.seq for x in BASE))
            self.assertEqual({s for _,s,*_ in u},{s for s,(k,_) in led if k=="ADOPTED"})
            self.assertTrue(all(b[0]-a[0]>=3 for a,b in zip(u,u[1:])))

    def test_sparse_oracle(self):
        n=0
        for a,b in combinations(range(10),2):
            for mode in ("EVENT","PERIODIC"):
                e=(Event(1,a,a),Event(2,b,b))
                if mode=="EVENT":
                    expected=[(a,1),(max(a+3,b),2)]
                else:
                    tick=lambda x: 3*((x+2)//3)
                    expected=([(tick(b),2)] if tick(a)==tick(b)
                              else [(tick(a),1),(tick(b),2)])
                self.assertEqual([(t,s) for t,s,*_ in replay(e,mode)[1]],expected)
                n+=1
        self.assertEqual(n,90)

def report():
    print("event-paper-v1; virtual ms; pending=one; physical=UNVERIFIED")
    shifted=(Event(1,1,1),Event(2,5,5),Event(3,10,10))
    for label,events in (("burst",BASE),("shifted",shifted),
                         ("expiry",(Event(1,3,3),Event(2,0,4)))):
        for mode in ("EVENT","PERIODIC"):
            print(label,mode,*replay(events,mode))
    print("grid=90 independent sparse schedules; columns=adoption_tick,seq,age,value")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
