import json
from pathlib import Path

ORIGINAL={"data","stopped","failed"}
CANCEL={"cancel-ok","too-late","not-found"}

def review(epoch,original,cancel,deadline,cutoff,rows):
    if (not all(isinstance(x,str) and x for x in (epoch,original,cancel)) or original==cancel
            or not all(type(x) is int and x>=0 for x in (deadline,cutoff))):
        raise ValueError("contract")
    classified={}
    seen=set()
    late=[]
    foreign=[]
    for rnd,ident,at,result in rows:
        if (not isinstance(rnd,str) or not rnd or ident not in (original,cancel)
                or type(at) is not int or at<0 or (rnd,ident) in seen
                or result not in (ORIGINAL if ident==original else CANCEL)):
            raise ValueError("receipt")
        seen.add((rnd,ident))
        if at>=cutoff:
            late.append((rnd,ident))
        elif rnd!=epoch:
            foreign.append((rnd,ident))
        else:
            classified[ident]=(at,result)
    out=classified.get(original)
    c=classified.get(cancel)
    if out is None:
        operation,adoption="pending","unproved"
    else:
        at,operation=out
        adoption=("adopt" if at<deadline else "expired") if operation=="data" else "no-result"
    consistent = not (c and c[1]=="cancel-ok" and out and operation!="stopped")
    if not consistent:
        adoption = "quarantine"
    return {"operation":operation,"cancel":c[1] if c else "pending","adoption":adoption,
            "buffer":"keep" if out is None or not consistent else "retire-paper",
            "consistent": consistent,
            "foreign":sorted(foreign),"outside":sorted(late)}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    for cutoff in (10,11,12,15):
        print(cutoff,json.dumps(review(**dict(f,cutoff=cutoff))))
