"""Synthetic event coalescing, no real wake handler or device interface."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Event:
    t:int
    key:str
    critical:bool=False
def replay(events,window):
    if type(window) is not int or window<0: raise ValueError("invalid window")
    accepted={}
    previous=-1
    results=[]
    for event in events:
        if type(event.t) is not int or event.t<0 or event.t<previous or not event.key or type(event.critical) is not bool:
            raise ValueError("invalid event")
        previous=event.t
        prev=accepted.get(event.key)
        if event.critical:
            results.append((event.t,event.key,"PRIORITY"))
            accepted[event.key]=event.t
        elif prev is not None and event.t-prev<window:
            results.append((event.t,event.key,"SUPPRESSED"))
        else:
            results.append((event.t,event.key,"ACCEPTED"))
            accepted[event.key]=event.t
    return results
if __name__=="__main__":
    events=[Event(0,"status"),Event(3,"status"),Event(4,"sample"),
            Event(9,"status",True),Event(10,"status"),Event(19,"status"),Event(29,"status")]
    expected=["ACCEPTED","SUPPRESSED","ACCEPTED","PRIORITY","SUPPRESSED","ACCEPTED","ACCEPTED"]
    assert [x[2] for x in replay(events,10)]==expected
    assert len([x for x in replay(events,0) if x[2]!="SUPPRESSED"])==7
    assert [x[2] for x in replay([Event(0,"x"),Event(9,"x"),Event(10,"x")],10)]==["ACCEPTED","SUPPRESSED","ACCEPTED"]
    assert replay([],10)==[]
    for rows,w in [(events,-1),([Event(2,"x"),Event(1,"x")],10),([Event(True,"x")],10),([Event(1,"")],10)]:
        try: replay(rows,w)
        except ValueError: pass
        else: raise AssertionError("invalid replay accepted")
    print(replay(events,10))
