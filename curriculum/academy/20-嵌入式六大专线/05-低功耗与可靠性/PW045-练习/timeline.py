"""Synthetic shared-unit clocks with uncertain constant offsets."""
from dataclasses import dataclass
import unittest

@dataclass(frozen=True)
class Event:
    key:str
    clock:str
    window:tuple | None

def compare(events, offsets, questions):
    def box(x):
        return (type(x) is tuple and len(x)==2 and
                all(type(n) is int for n in x) and x[0]<=x[1])
    by={}
    for e in events:
        if not e.key or not e.clock or e.key in by or (e.window is not None and not box(e.window)):
            raise ValueError("invalid or duplicate event")
        by[e.key]=e
    for clock,w in offsets.items():
        if not clock or not box(w): raise ValueError("invalid offset")
    out={}
    for key,a,b in questions:
        if not key or key in out or a not in by or b not in by or a==b:
            raise ValueError("invalid comparison")
        x,y=by[a],by[b]
        if x.window is None or y.window is None:
            out[key]=("NO_EVENT_EVIDENCE",None)
            continue
        if x.clock==y.clock: d=(0,0)
        elif x.clock in offsets and y.clock in offsets:
            u,v=offsets[x.clock],offsets[y.clock]
            d=(v[0]-u[1],v[1]-u[0])
        else:
            out[key]=("NO_COMMON_TIME",None)
            continue
        lo,hi=y.window[0]-x.window[1]+d[0],y.window[1]-x.window[0]+d[1]
        out[key]=("AFTER" if lo>0 else "BEFORE" if hi<0 else
                  "SAME_TICK" if lo==hi==0 else "ORDER_OPEN",(lo,hi))
    return out

class Cases(unittest.TestCase):
    def test_offset_reorders_and_missing(self):
        events=[Event("edge","A",(10,10)),Event("probe","B",(3,4)),
                Event("sample","Z",(5,5)),Event("lost","A",None)]
        q=[("cross","edge","probe"),("unknown","probe","sample"),
           ("missing","edge","lost")]
        want={"cross":("AFTER",(1,3)),"unknown":("NO_COMMON_TIME",None),
              "missing":("NO_EVENT_EVIDENCE",None)}
        off={"A":(0,0),"B":(8,9)}
        self.assertEqual(compare(events,off,q),want)
        self.assertEqual(compare(events[::-1],off,q),want)
    def test_same_clock_and_touching(self):
        e=[Event("a","A",(1,2)),Event("b","A",(2,4)),Event("c","A",(1,1)),Event("d","A",(1,1))]
        got=compare(e,{"A":(-200,200)},[("touch","a","b"),("reverse","b","c"),("equal","c","d")])
        self.assertEqual(got,{"touch":("ORDER_OPEN",(0,3)),"reverse":("BEFORE",(-3,-1)),
                              "equal":("SAME_TICK",(0,0))})
    def test_bad_schema(self):
        for e,o in [([Event("a","t",(2,1))],{}),([Event("a","t",(True,2))],{}),
                    ([],{"a":(1,-1)})]:
            with self.assertRaises(ValueError): compare(e,o,[])
if __name__=="__main__":
    unittest.main()
