"""Fixed synthetic recovery episode, no driver/board/measured clock."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Sample:
    at:int
    era:int
    complete:bool
    measured:bool
def first(wake,stable,peripheral,data,expected_era,max_delay):
    if any(type(x) is not int or x<0 for x in (wake,expected_era,max_delay)) or any(
            t is not None and (type(t) is not int or t<wake) for t in (stable,peripheral)):
        raise ValueError("invalid evidence")
    if stable is None or peripheral is None:return "NOT_READY",None
    if peripheral<stable:return "OUT_OF_ORDER",None
    prev=wake-1
    for x in data:
        if type(x.at) is not int or x.at<prev or x.at<wake or type(x.era) is not int or type(x.complete) is not bool or type(x.measured) is not bool:
            raise ValueError("invalid sample")
        prev=x.at
    for x in data:
        if x.at>=peripheral and x.era==expected_era and x.complete and x.measured:
            return ("ON_TIME" if x.at-wake<=max_delay else "LATE"),x.at
    return "NO_VALID_SAMPLE",None
if __name__=="__main__":
    rows=[Sample(1,2,True,True),Sample(6,1,True,True),
          Sample(7,2,False,True),Sample(8,2,True,False),Sample(9,2,True,True)]
    assert first(0,3,5,rows,2,9)==("ON_TIME",9)
    assert first(0,3,5,rows,2,8)==("LATE",9)
    assert first(0,None,5,rows,2,10)==("NOT_READY",None)
    assert first(0,5,3,rows,2,10)==("OUT_OF_ORDER",None)
    assert first(0,3,5,rows[:-1],2,10)==("NO_VALID_SAMPLE",None)
    for args in [(0,True,5,rows,2,10),(0,3,5,rows[::-1],2,10),(1,0,5,rows,2,10)]:
        try: first(*args)
        except ValueError: pass
        else: raise AssertionError("bad episode accepted")
    print(first(0,3,5,rows,2,9))
