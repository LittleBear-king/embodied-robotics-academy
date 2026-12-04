import json
from fractions import Fraction
from pathlib import Path

def account(page_bytes,processes,pages):
    if (type(page_bytes) is not int or page_bytes<1 or not processes
            or not all(isinstance(x,str) and x for x in processes) or len(set(processes))!=len(processes)):
        raise ValueError("contract")
    seen=set()
    slots=set()
    out={p:dict(span=0,rss=0,pss=Fraction(),anon=0,private=0,anon_private=0) for p in processes}
    resident=0
    for ident,backing,live,maps in pages:
        if (not isinstance(ident,str) or not ident or ident in seen
                or backing not in ("anonymous","file") or type(live) is not bool or not maps):
            raise ValueError("page")
        seen.add(ident)
        resident+=page_bytes if live else 0
        for p,slot in maps:
            if p not in out or not isinstance(slot,str) or not slot or (p,slot) in slots:
                raise ValueError("mapping")
            slots.add((p,slot))
            row=out[p]
            row["span"]+=page_bytes
            if live:
                row["rss"]+=page_bytes
                row["pss"]+=Fraction(page_bytes,len(maps))
                row["anon"]+=page_bytes if backing=="anonymous" else 0
                if len(maps)==1:
                    row["private"]+=page_bytes
                    row["anon_private"]+=page_bytes if backing=="anonymous" else 0
    return resident,out

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    resident,out=account(**fixture())
    print("unique-resident",resident)
    for p,row in out.items():
        print(p,*(f"{k}={v}" for k,v in row.items()))
