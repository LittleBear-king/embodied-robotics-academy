"""Offline exact synthetic V/I pair energy; rejects different ports and timestamps."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Observation:
    port:str
    start:int
    stop:int
    value:int

def account(voltage,current,port,end):
    if type(end) is not int or end<=0 or not voltage or len(voltage)!=len(current):
        raise ValueError("incomplete boundary")
    cursor,total=0,0
    for v,i in zip(voltage,current):
        if v.port!=port or i.port!=port:
            raise ValueError("different measurement port")
        if (v.start,v.stop)!=(i.start,i.stop) or v.start!=cursor or v.stop<=v.start:
            raise ValueError("nonmatching or discontinuous time")
        if type(v.value) is not int or type(i.value) is not int or min(v.value,i.value)<0:
            raise ValueError("invalid observation")
        total+=v.value*i.value*(v.stop-v.start)
        cursor=v.stop
    if cursor!=end: raise ValueError("incomplete end")
    return total

if __name__=="__main__":
    from dataclasses import replace
    b,chip="battery","chip"
    vin=[Observation(b,0,10,5000),Observation(b,10,20,4800)]
    iin=[Observation(b,0,10,40),Observation(b,10,20,20)]
    vo=[Observation(chip,0,10,3300),Observation(chip,10,20,3300)]
    io=[Observation(chip,0,10,50),Observation(chip,10,20,25)]
    assert account(vin,iin,b,20)==2960000
    assert account(vo,io,chip,20)==2475000
    for a,c,p,w in [(vin,io,b,20),(vin,iin,b,21),(vin,iin[::-1],b,20),
                     (vin,[replace(iin[0],start=1),iin[1]],b,20),
                     (vin,iin[:1],b,20),(vin,[replace(iin[0],value=-1),iin[1]],b,20)]:
        try: account(a,c,p,w)
        except ValueError: pass
        else: raise AssertionError("malformed port evidence admitted")
    print(account(vin,iin,b,20),account(vo,io,chip,20))
