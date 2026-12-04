"""Exact synthetic duty-cycle bookkeeping, independently validates union coverage."""
from fractions import Fraction
def analyze(intervals,window):
    if type(window) is not int or window<=0: raise ValueError("window")
    spaces={}
    occupied=set()
    for resource,start,end in intervals:
        if type(start) is not int or type(end) is not int or not 0<=start<end<=window:
            raise ValueError("interval")
        seen=spaces.setdefault(resource,set())
        segment=set(range(start,end))
        if seen&segment: raise ValueError("double-labelled resource")
        seen.update(segment)
        occupied.update(segment)
    return {r:Fraction(len(s),window) for r,s in spaces.items()},Fraction(len(occupied),window)
if __name__=="__main__":
    base=[("sensor",0,12),("processor",8,22),("link",20,32)]
    per,system=analyze(base,100)
    assert list(per.values())==[Fraction(12,100),Fraction(14,100),Fraction(12,100)]
    assert system==Fraction(32,100) != sum(per.values())
    assert analyze(base+[("sensor",50,62)],100)[1]==Fraction(44,100)
    assert analyze(base,200)[1]==Fraction(16,100)
    assert analyze([],100)==({},0)
    for data,w in [(base,0),(base+[("sensor",11,13)],100),
        (base+[("sensor",-1,0)],100),(base+[("sensor",99,101)],100),
        (base+[("sensor",40,40)],100)]:
        try: analyze(data,w)
        except ValueError: pass
        else: raise AssertionError("invalid observation admitted")
    print(per,system)
