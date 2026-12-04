"""Fictional preemption evidence. No process, source event, or system input."""
import argparse
import json
from collections import Counter

# State time and evidence clocks are stipulated in the handout.
STATES = ((0,4,"running"),(4,7,"ready"),(7,10,"running"),(10,12,"blocked"),
          (12,13,"ready"),(13,16,"running"),(16,18,"ready"),(18,20,"unknown"))
# ID, linked request, end of declared guard, actual switch-out witness,
# resume measurement (if known), last reliable ready endpoint.
LINKED = (("P",1,3,4,7,7),("Q",14,15,16,None,18))


def split(request, release, switch):
    if not 0 <= request <= release <= switch:
        raise ValueError("misordered timeline")
    return release-request, switch-release


def episode(row):
    tag, request, release, switch, resume, ready_stop = row
    p, q = split(request,release,switch)
    if ready_stop < switch or (resume is not None and resume != ready_stop):
        raise ValueError("invalid ready proof")
    return {"id":tag,"request_to_switch":p+q,"declared_guard_overlap":p,
            "after_guard_to_switch":q,"known_ready":ready_stop-switch,
            "full_resume_delay":None if resume is None else resume-switch}


def require(ok,label):
    if not ok:
        raise SystemExit(label)


def report():
    tally=Counter()
    last=0
    for start,end,state in STATES:
        require(start==last and end>start,"state partition")
        tally[state]+=end-start
        last=end
    results=[episode(row) for row in LINKED]
    require(tally=={"running":10,"ready":6,"blocked":2,"unknown":2} and last==20,
            "state conservation")
    require([r["request_to_switch"] for r in results]==[3,2],"request matched")
    require([r["declared_guard_overlap"] for r in results]==[2,1]
            and [r["after_guard_to_switch"] for r in results]==[1,1],"subintervals")
    require([r["full_resume_delay"] for r in results]==[3,None]
            and [r["known_ready"] for r in results]==[3,2],"resume proof")
    require(LINKED[1][3]-LINKED[0][3]==12,"displacement spacing")
    try:
        split(4,3,8)
    except ValueError:
        pass
    else:
        raise SystemExit("misordered evidence accepted")
    grid=0
    for r in range(4):
        for h in range(r,9):
            for s in range(h,9):
                left,right=split(r,h,s)
                oracle=(sum(i<h for i in range(r,s)),sum(i>=h for i in range(r,s)))
                require((left,right)==oracle and left+right==s-r,"slot partition")
                grid+=1
    require(grid==130,"grid size")
    return {"window":last,"states":dict(tally),"episodes":results,
            "switch_spacing":12,"unpaired_request_ticks":[8],
            "blocked_ticks_not_used_for_preempt_wait":2,"grid":grid,"groups":7}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
