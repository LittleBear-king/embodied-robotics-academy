import argparse
import itertools
import json
from pathlib import Path


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("report",type=Path)
    r=json.loads(p.parse_args().report.read_text())
    expected={
      "arc_trap":["VERIFIED",[["A",-170,-340,"CLEAR"]],[["A",-170]],340],
      "disconnected":["BLOCKED",[["A",-170,-340,"BLOCKED"]],[],None],
      "other_branch":["VERIFIED",[["B",130,-40,"CLEAR"],["A",-170,-340,"BLOCKED"]],[["B",130]],40],
      "multiple_turns":["VERIFIED",[["A",370,20,"CLEAR"],["A",10,-340,"CLEAR"]],[["A",370]],20],
      "unknown_shorter":["BEST_KNOWN_ONLY",[["A",370,20,"UNKNOWN"],["A",10,-340,"CLEAR"]],[["A",10]],340],
      "only_unknown":["NO_VERIFIED",[["A",370,20,"UNKNOWN"]],[],None],
      "closed_touch":["BLOCKED",[["A",20,20,"BLOCKED"]],[],None],
      "half_tie":["VERIFIED",[["A",-180,-180,"CLEAR"],["A",180,180,"CLEAR"]],[["A",-180],["A",180]],180],
      "no_lift":["NO_LIFT",[],[],None],
      "bad_start":["INVALID_START",[],[],None],
      "no_movement":["VERIFIED",[["A",0,0,"CLEAR"]],[["A",0]],0],
      "known_precedence":["BLOCKED",[["A",40,40,"BLOCKED"]],[],None],
    }
    check(r["cards"]==expected,"manual scenarios")
    rows={(p,q,lo,hi,mask):res for p,q,lo,hi,mask,res in r["grid"]}
    keys={(p,q,lo,hi,mask) for p,q,(lo,hi),mask in itertools.product((-170,-30,0,170,200),
          (-170,0,30,180),((-175,175),(-180,400)),range(4))}
    check(len(r["grid"])==len(keys)==160 and set(rows)==keys,"grid identity")
    for (p,q,lo,hi,mask),res in rows.items():
        if p not in range(lo,hi+1):
            check(res==["INVALID_START",[],[],None],"invalid start")
            continue
        targets=sorted((t for t in range(lo,hi+1) if (t-q)%360==0),
                        key=lambda v:(abs(v-p),v))
        data=[]
        for t in targets:
            visited=set(range(min(p,t),max(p,t)+1))
            closed=mask&1 and visited.intersection(range(-10,11))
            unwitnessed=mask&2 and visited.intersection(range(160,176))
            data.append(["A",t,t-p,"BLOCKED" if closed else "UNKNOWN" if unwitnessed else "CLEAR"])
        check(res[1]==data,"path sets")
        verified=[t for _,t,_,mode in data if mode=="CLEAR"]
        maybe=[t for _,t,_,mode in data if mode=="UNKNOWN"]
        if not verified:
            mode="NO_LIFT" if not targets else "NO_VERIFIED" if maybe else "BLOCKED"
            check(res==[mode,data,[],None],"empty result")
        else:
            best=min(abs(t-p) for t in verified)
            mode="BEST_KNOWN_ONLY" if any(abs(t-p)<=best for t in maybe) else "VERIFIED"
            check(res==[mode,data,[["A",t] for t in verified if abs(t-p)==best],best],"best verified")
    check(r["hardware"]=="NOT_RUN" and r["evidence"]=="SYNTHETIC_ONLY" and
          r["trajectory"]=="NOT_PLANNED" and r["real_collision"]=="NOT_CHECKED" and
          r["control"]=="NOT_AUTHORIZED","scope")
    print("ARM028: 12 paper cards, 160 lift/interval cases, synthetic only")
