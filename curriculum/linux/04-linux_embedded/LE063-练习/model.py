"""Only fictional byte pools and time intervals, no device I/O."""
from fractions import Fraction
from pathlib import Path
import json

FIXTURE=Path(__file__).with_name("cases.json")
UNIT={"B":1,"KiB":1<<10,"MiB":1<<20,"MB":10**6}

def bytes_of(n,unit):
    if unit not in UNIT:
        raise ValueError("ambiguous unit")
    size=Fraction(n)*UNIT[unit]
    if size<0 or size.denominator!=1:
        raise ValueError("requires nonnegative integer bytes")
    return size.numerator

def align(n,q):
    if n<0 or q<=0:
        raise ValueError("invalid extent")
    return ((n+q-1)//q)*q

def compute(pools,rows):
    objects={}
    for pool,obj,start,end,lo,hi in rows:
        if pool not in pools or start>=end or lo<0 or (hi is not None and hi<lo):
            return {"status":"reject"}
        group=objects.setdefault(pool,{})
        if obj not in group:
            group[obj]=((lo,hi),[])
        bounds,windows=group[obj]
        if bounds!=(lo,hi):
            return {"status":"reject"}
        windows.append((start,end))
    results={}
    for p,(total,reserve) in pools.items():
        if not 0<=reserve<=total:
            return {"status":"reject"}
        net=total-reserve
        group=objects.get(p,{})
        points=sorted({t for _,windows in group.values() for win in windows for t in win})
        low=[0]
        high=[0]
        for t in points[:-1]:
            used=[span for span,w in group.values() if any(a<=t<b for a,b in w)]
            low.append(sum(a for a,_ in used))
            high.append(None if any(b is None for _,b in used) else sum(b for _,b in used))
        min_peak=max(low)
        max_peak=None if None in high else max(high)
        state="fail" if min_peak>net else "pass" if max_peak is not None and max_peak<=net else "unknown"
        results[p]=dict(status=state,net=net,peak=[min_peak,max_peak],
                        spare=[None if max_peak is None else net-max_peak,net-min_peak])
    states=[r["status"] for r in results.values()]
    result="fail" if "fail" in states else "unknown" if "unknown" in states else "pass"
    return dict(status=result,pools=results,real_update="not_tested")

def report():
    d=json.loads(FIXTURE.read_text())
    def m(n):
        return None if n is None else bytes_of(n,"MiB")
    pools={k:tuple(map(m,x)) for k,x in d["pools"].items()}
    rows=[(*r[:4],m(r[4]),m(r[5])) for r in d["rows"]]
    scratch=rows[-1]
    return dict(base=compute(pools,rows),
           overlap=compute(pools,rows[:-1]+[(scratch[0],scratch[1],1,4,*scratch[4:])]),
           duplicate_copy=compute(pools,rows[:4]+[("data","copy",0,2,m(30),m(30))]+rows[5:]),
           interval=compute(pools,rows[:-1]+[(*scratch[:4],m(45),m(55))]),
           larger_slot=compute(pools,[(*rows[0][:4],m(94),m(94))]+rows[1:]))

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
