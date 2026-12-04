"""Deterministic toy segment ledger. No physical or video input."""
import sys,json
from pathlib import Path
from bisect import bisect_right

def fixtures():
    limits=[2,5,8,11]
    valid=[[i,v,"r1",True] for i,v in enumerate([0,0,1,4,9,8,8,7,6,2,0,0])]
    return dict(normal=(limits,valid),reverse=(limits,valid[::-1]),
                no_terminal=(limits,[x for x in valid if x[0]!=7]),
                old_terminal=(limits,[(*x[:2],"old",True) if x[0]==7 else x for x in valid]),
                hidden_terminal=(limits,[(*x[:3],False) if x[0]==7 else x for x in valid]),
                conflict=(limits,valid+[[7,6,"r1",True]]),
                identical_duplicate=(limits,valid+[valid[7]]),
                no_hold=([2,5,5,11],valid),no_return=([2,5,8,8],valid),
                inverted=([2,8,5,11],valid),rebound=(limits,[(*x[:1],2,*x[2:]) if x[0]==10 else x for x in valid]),
                terminal_zero=(limits,[(*x[:1],0,*x[2:]) if x[0]==7 else x for x in valid]),
                missing_return=(limits,[x for x in valid if x[0]!=10]))

def reduce(bounds,rows):
    if any(x>y for x,y in zip(bounds,bounds[1:])):
        return dict(error="nonmonotonic")
    bins={k:[] for k in ("pre","move","hold","return","post")}
    ledger={}
    for t,v,gen,visible in rows:
        if gen=="r1" and visible:
            ledger.setdefault(t,set()).add(v)
    for t,vs in sorted(ledger.items()):
        bins[tuple(bins)[bisect_right(bounds,t)]].append([t,sorted(vs)])
    def pick(first,stop,target):
        if first==stop:
            return ["empty",None,None]
        slot=stop-1
        vs=ledger.get(slot,set())
        if len(vs)!=1:
            return ["missing" if not vs else "conflict",slot,None]
        return ["known",slot,next(iter(vs))-target]
    return dict(bins=bins, action=pick(bounds[1],bounds[2],8),
                neutral=pick(bounds[2],bounds[3],0))

def main():
    f=fixtures()
    obj=dict(raw=f, result={k:reduce(*v) for k,v in f.items()})
    out=json.dumps(obj,sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:
        print(out,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2])
        p.mkdir()
        (p/"report.json").write_text(out,encoding="utf8")
    else:
        raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":
    main()
