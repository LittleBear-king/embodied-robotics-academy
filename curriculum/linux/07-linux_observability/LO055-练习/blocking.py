"""Synthetic blocking and dispatch intervals. No live inputs or measurement."""
import argparse
import json
from collections import Counter

STATES = (
    (0,2,"running"),(2,7,"blocked"),(7,10,"ready"),(10,12,"running"),
    (12,14,"blocked"),(14,20,"ready"),(20,22,"running"),
    (22,24,"blocked"),(24,26,"unknown"),
)
# ID, start of off-CPU interval, external notice (not readiness),
# ready proof, actual resume, last proved block endpoint.
CARDS = (
    ("P",2,4,7,10,7),
    ("Q",12,13,14,20,14),
    ("R",22,None,None,None,24),
)


def decompose(card):
    tag, start, notice, ready, resume, known_stop = card
    if start < 0 or known_stop < start:
        raise ValueError("invalid bounded evidence")
    if notice is not None and not start <= notice <= known_stop:
        raise ValueError("notice outside stipulated episode")
    if ready is None:
        if resume is not None:
            raise ValueError("missing ready proof before complete pair")
        return {"id":tag,"off_cpu":None,"blocked_prefix":known_stop-start,
                "ready":None,"notice_to_ready":None}
    if not start <= ready == known_stop or (resume is not None and resume < ready):
        raise ValueError("misordered state")
    return {"id":tag, "off_cpu":None if resume is None else resume-start,
            "blocked_prefix":ready-start,"ready":None if resume is None else resume-ready,
            "notice_to_ready":None if notice is None else ready-notice}


def require(ok,label):
    if not ok:
        raise SystemExit(label)


def report():
    mass=Counter()
    last=0
    for start,end,kind in STATES:
        require(start==last and end>start,"state partition")
        mass[kind]+=end-start
        last=end
    require(dict(mass)=={"running":6,"blocked":9,"ready":9,"unknown":2} and last==26,
            "state totals")
    pp,qq,rr=(decompose(c) for c in CARDS)
    require((pp["off_cpu"],pp["blocked_prefix"],pp["ready"],pp["notice_to_ready"]) ==
            (8,5,3,3),"episode P")
    require((qq["off_cpu"],qq["blocked_prefix"],qq["ready"],qq["notice_to_ready"]) ==
            (8,2,6,1),"episode Q")
    require((rr["off_cpu"],rr["blocked_prefix"],rr["ready"])==(None,2,None),
            "absence of end proof")
    for malformed in (("bad",1,2,None,8,4),("bad",1,7,5,9,5)):
        try:
            decompose(malformed)
        except ValueError:
            pass
        else:
            raise SystemExit("contradiction accepted")
    grid=0
    for start in range(4):
        for ready in range(start+1,8):
            for last_run in range(ready+1,9):
                row=decompose(("G",start,(start+ready)//2,ready,last_run,ready))
                slots=Counter("blocked" if i<ready else "ready" for i in range(start,last_run))
                require((row["blocked_prefix"],row["ready"],row["off_cpu"])==
                        (slots["blocked"],slots["ready"],sum(slots.values())),"slot oracle")
                grid+=1
    require(grid==74,"grid size")
    return {"states":dict(mass),"window":last,"episodes":[pp,qq,rr],"grid":grid,"groups":7}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
