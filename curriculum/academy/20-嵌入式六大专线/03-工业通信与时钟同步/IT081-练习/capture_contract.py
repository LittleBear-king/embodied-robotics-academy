from itertools import product

SCOPE=("paper-demo", 7)
WANTED={"enqueue":{"id","tick"}, "adopt":{"id","tick"}, "wire":{"id","tick"}}
PROFILE={
    "app_meta":({"enqueue","adopt"},{"id","tick"},"observer",1),
    "queue_meta":({"enqueue"},{"id","tick"},"maintainer",2),
    "wire_meta":({"wire"},{"id","tick"},"maintainer",3),
    "payload_archive":({"enqueue","adopt","wire"},{"id","tick","payload"},"custodian",7),
}


def review(point, event, fields, actor, grant, scope, lo, hi, coverage, present):
    seen_events, exposed, role, cost=PROFILE[point]
    if (not grant or scope!=SCOPE or actor!=role or not 2<=lo<=hi<=8
            or not fields<=exposed or not fields<={"id","tick"}):
        return "DENIED"
    if event not in seen_events or not WANTED[event]<=fields:
        return "NOT_OBSERVABLE"
    if cost>3:
        return "OVER_BUDGET"
    if present:
        return "OBSERVED"
    return "NO_RECORD_IN_COVERED_WINDOW" if coverage else "UNKNOWN_COVERAGE"


def main():
    fields={"id","tick"}
    def q(p="app_meta",e="adopt",f=fields,a="observer",g=True,s=SCOPE,l=2,h=8,c=True,o=True):
        return review(p,e,f,a,g,s,l,h,c,o)
    cases=[
        (q(),"OBSERVED"),
        (q(e="wire"),"NOT_OBSERVABLE"),
        (q("queue_meta",a="maintainer"),"NOT_OBSERVABLE"),
        (q("queue_meta","enqueue",a="maintainer"),"OBSERVED"),
        (q("wire_meta","wire",a="maintainer"),"OBSERVED"),
        (q("wire_meta","wire"),"DENIED"),
        (q(g=False),"DENIED"),
        (q(s=("paper-demo",6)),"DENIED"),
        (q(s=("other",7)),"DENIED"),
        (q(l=1),"DENIED"),
        (q(l=8,h=2),"DENIED"),
        (q(l=8,h=8),"OBSERVED"),
        (q(h=9),"DENIED"),
        (q(f={"id"}),"NOT_OBSERVABLE"),
        (q("payload_archive",f={"id","tick","payload"},a="custodian"),"DENIED"),
        (q("payload_archive",a="custodian"),"OVER_BUDGET"),
        (q(o=False),"NO_RECORD_IN_COVERED_WINDOW"),
        (q(o=False,c=False),"UNKNOWN_COVERAGE"),
        (q(c=False),"OBSERVED"),
    ]
    for i,(got,want) in enumerate(cases,1):
        if got!=want:
            raise AssertionError((i,got,want))
    grid=0
    authorized={("app_meta","observer"),("queue_meta","maintainer"),
                ("wire_meta","maintainer"),("payload_archive","custodian")}
    visible={"app_meta":{"enqueue","adopt"},"queue_meta":{"enqueue"},
             "wire_meta":{"wire"},"payload_archive":set(WANTED)}
    valid_windows={(x,y) for x in range(2,9) for y in range(x,9)}
    for p,e,f,a,g,s,(lo,hi),ok,o in product(
            PROFILE,WANTED,(frozenset(fields),frozenset({"id"}),frozenset({"payload"})),
            ("observer","maintainer","custodian"),(False,True),(SCOPE,("paper-demo",6)),
            ((1,8),(2,8),(8,8),(8,2),(2,9)),(False,True),(False,True)):
        if not (g and s==SCOPE and (p,a) in authorized and (lo,hi) in valid_windows
                and f in (fields,{"id"})):
            expected="DENIED"
        elif e not in visible[p] or f!=fields:
            expected="NOT_OBSERVABLE"
        elif p=="payload_archive":
            expected="OVER_BUDGET"
        else:
            expected={(True,True):"OBSERVED",(False,True):"OBSERVED",
                      (True,False):"NO_RECORD_IN_COVERED_WINDOW",(False,False):"UNKNOWN_COVERAGE"}[ok,o]
        got=q(p,e,f,a,g,s,lo,hi,ok,o)
        if got!=expected:
            raise AssertionError((p,e,f,a,g,s,lo,hi,ok,o,got,expected))
        grid+=1
    print("SYNTHETIC ONLY: capture-plan review; no interfaces, clock or captured traffic")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent permission contrasts")


if __name__=="__main__":
    main()
