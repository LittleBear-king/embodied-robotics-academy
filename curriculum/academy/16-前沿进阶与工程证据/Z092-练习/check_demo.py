import json
import sys
from itertools import product
from pathlib import Path

def need(ok,why):
    if not ok:
        raise SystemExit(why)

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_demo.py REPORT")
    d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    need(set(d)=={"version","counts","rows"} and d["version"]=="Z092.paper.1","root")
    need(len(d["rows"])==1152,"length")
    counts=dict(wrong_seal=576,wrong_instance=288,wrong_state=144,wrong_epoch=72,
                wrong_method=36,direct=12,bridge=1,no_bridge=23)
    need(d["counts"]==counts,"hand counts")
    choices=("D1","D2","D3")
    seals=("paper-one","paper-two","paper-three")
    table={(u,u,p,a):"direct" for u,p,a in product(choices,("region","annotation"),(False,True))}
    table[("D2","D1","region",True)]="bridge"
    seen=[]
    for i,(target,source,purpose,authorized,*bits) in enumerate(product(
            choices,choices,("region","annotation"),*([(False,True)]*6))):
        r=d["rows"][i]
        need(type(r.get("authorized")) is bool,f"row {i} auth type")
        missing=[name for name,bit in zip(("wrong_seal","wrong_instance","wrong_state",
                                           "wrong_epoch","wrong_method"),bits) if not bit]
        verdict=missing[0] if missing else table.get((target,source,purpose,authorized),"no_bridge")
        seal,inst,state,epoch,method=[ab[bit] for ab,bit in zip(
            [("other-paper",seals[choices.index(source)]),("T-1","S-1"),("Q-2","Q-1"),
             ("E-2","E-1"),("M-2","M-1")],bits)]
        cite=source if verdict in ("direct","bridge") else None
        need(r==dict(target=target,source=source,purpose=purpose,authorized=authorized,
                     seal=seal,instance=inst,state=state,epoch=epoch,method=method,
                     result=verdict,cite_source=cite),f"row {i} differs")
        if verdict=="bridge":
            seen.append((source,target,purpose,authorized,cite))
    need(seen==[("D1","D2","region",True,"D1")],"direction and provenance")
    print("Z092: 1152 independent masks/table rows; 12 direct, one limited bridge; source retained")

if __name__=="__main__":
    main()
