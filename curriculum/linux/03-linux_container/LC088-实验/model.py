"""Finite paper accounting, no resource stress, clocks, jobs or network."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def replay(policy, events):
    total,reserve,quiet,needed=[policy[k] for k in ("total","reserve","quiet_limit","quiet_windows")]
    if not all(type(v) is int for v in (total,reserve,quiet,needed)) or not (
            0<reserve<total and 0<=quiet<=total-reserve and needed>0):
        raise ValueError("bad policy")
    inflight,seen,log={},set(),[]
    restricted, streak = False, 0
    for op, ident, kind, cost in events:
        if type(cost) is not int:
            raise ValueError("bad cost")
        used=sum(inflight.values())
        if op=="offer" and type(ident) is str and ident and kind in ("normal","essential") and cost>0:
            if ident in seen:
                raise ValueError("duplicate attempt")
            seen.add(ident)
            if restricted and kind=="normal":
                log.append("deny:protect")
            elif used+cost > (total-reserve if kind=="normal" else total):
                restricted=True
                streak=0
                log.append("deny:budget")
            else:
                inflight[ident]=cost
                streak=0
                log.append("accepted")
        elif op=="finish" and ident in inflight and kind=="" and cost==0:
            del inflight[ident]
            log.append("finished")
        elif (ident,kind,cost)==("","",0) and op=="observe":
            streak=streak+1 if restricted and used<=quiet else 0
            log.append("quiet" if streak else "not_quiet")
        elif (ident,kind,cost)==("","",0) and op=="resume":
            if restricted and streak>=needed:
                restricted,streak=False,0
                log.append("paper_resumed")
            else:
                log.append("unproven:resume")
        else:
            raise ValueError("bad event")
    return log,inflight,restricted

if __name__=="__main__":
    d=load()
    print(*replay(d["policy"],d["events"]),sep="\n")
    print("real_overload_and_recovery=NOT_RUN")
