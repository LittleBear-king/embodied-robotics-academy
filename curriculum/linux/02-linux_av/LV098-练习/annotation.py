"""Synthetic offline annotation ledger: no media, devices, or external input."""
import itertools
import json
import sys
from collections import Counter
from dataclasses import dataclass, replace

RUN = "burst/detail/ab/B"
BASE = ("sf-lv098-r1", RUN, "virtual-q", "receiver-adopted")
DEADLINE = 14
Q_BUDGET, S_BUDGET = 7, 5

@dataclass(frozen=True)
class Event:
    token: str
    identity: tuple
    slot: int
    kind: str
    lo: int
    hi: int
    epoch: int

@dataclass(frozen=True)
class Note:
    token: str
    identity: tuple
    slot: int
    reporter: str
    revision: int
    parent: str | None
    label: str
    endpoint_refs: tuple
    cause: str | None
    stage_refs: tuple

def event(slot, kind, lo, hi=None, epoch=3):
    return Event(f"{slot}:{kind}", BASE, slot, kind, lo, lo if hi is None else hi, epoch)

EVENTS = (
    event(0,"source",0), event(0,"adopt",13),
    event(1,"source",1), event(1,"enqueue",3), event(1,"start",13),
    event(1,"done",16), event(1,"adopt",18),
    event(2,"source",2), event(2,"discard",9),
    event(3,"source",30), event(3,"done",39),
    event(4,"source",31,32), event(4,"adopt",45,46),
    event(5,"source",32), event(5,"enqueue",33), event(5,"start",34),
    event(5,"done",46), event(5,"adopt",49),
)

def refs(slot, *kinds):
    return tuple(f"{slot}:{kind}" for kind in kinds)

def note(slot, label, endpoint, cause=None, stage=(), reporter="reviewer-P", rev=1, parent=None):
    return Note(f"{slot}:{reporter}:{rev}", BASE, slot, reporter, rev, parent, label,
                refs(slot,*endpoint),cause,refs(slot,*stage))

N0 = note(0,"timely",("source","adopt"))
N1 = note(1,"late",("source","adopt"))
N1B = note(1,"late",("source","adopt"),"queue-over-budget",("enqueue","start"),
           rev=2,parent=N1.token)
N2 = note(2,"discarded",("source","discard"))
N3 = note(3,"missing-adoption",("source",))
N4 = note(4,"deadline-ambiguous",("source","adopt"))
N5 = note(5,"late",("source","adopt"),"service-over-budget",("start","done"))
N5_OTHER = note(5,"late",("source","adopt"),reporter="reviewer-Q")
NOTES = (N0,N1,N1B,N2,N3,N4,N5,N5_OTHER)

class Reject(ValueError):
    pass

def check(condition, reason):
    if not condition:
        raise Reject(reason)

def delta(first, last):
    return last.lo-first.hi, last.hi-first.lo

def outcome(first, adopt, discard):
    if adopt and discard:
        return "terminal-conflict", None
    if discard:
        return "discarded", None
    if not adopt:
        return "missing-adoption", None
    lo,hi = delta(first,adopt)
    if lo < 0:
        return "order-unresolved", (lo,hi)
    return ("timely" if hi <= DEADLINE else "late" if lo > DEADLINE
            else "deadline-ambiguous"), (lo,hi)

STAGES = {"queue-over-budget":("enqueue","start",Q_BUDGET),
          "service-over-budget":("start","done",S_BUDGET)}

def audit(events, notes):
    idx, kinds = {}, {}
    for e in events:
        check(e.identity == BASE and e.epoch == 3 and type(e.slot) is int and 0 <= e.slot < 6,
              "event-context")
        check(e.kind in {"source","adopt","discard","enqueue","start","done"}, "event-kind")
        check(type(e.lo) is int and type(e.hi) is int and 0 <= e.lo <= e.hi,"event-bounds")
        check(e.token not in idx and (e.slot,e.kind) not in kinds,"event-duplicate")
        idx[e.token], kinds[e.slot,e.kind] = e,e
    originals = {}
    for i in range(6):
        first = kinds.get((i,"source"))
        check(first is not None,"missing-source")
        adopt, discard = kinds.get((i,"adopt")), kinds.get((i,"discard"))
        label, ages = outcome(first,adopt,discard)
        originals[i] = {"status":label, "age":ages, "refs":tuple(
            e.token for e in (first,adopt,discard) if e)}
    note_ids, histories = {}, {}
    for n in notes:
        check(n.identity == BASE and type(n.slot) is int and n.slot in originals,"note-context")
        check(n.reporter in ("reviewer-P","reviewer-Q"),"note-author")
        check(n.token not in note_ids,"note-duplicate")
        check(type(n.revision) is int and n.revision>0,"revision-number")
        note_ids[n.token] = n
        histories.setdefault((n.slot,n.reporter),[]).append(n)
    heads, all_digests = {}, []
    for (slot,actor), rows in sorted(histories.items()):
        prev = None
        for rev,n in enumerate(sorted(rows,key=lambda x:x.revision),1):
            o = originals[slot]
            check(n.revision==rev,"revision-gap-or-fork")
            check(n.parent==(None if prev is None else prev.token),"revision-parent")
            check(n.endpoint_refs==o["refs"],"endpoint-refs")
            check(n.label==o["status"],"label-not-supported")
            support = None
            if n.cause is None:
                check(n.stage_refs==(),"orphan-stage-refs")
            else:
                check(n.label=="late" and n.cause in STAGES,"cause-scope")
                left,right,limit = STAGES[n.cause]
                check(all(k in idx and idx[k].slot == slot for k in n.stage_refs),"stage-context")
                check(tuple(idx[k].kind for k in n.stage_refs)==(left,right),"stage-kinds")
                a,b = (idx[k] for k in n.stage_refs)
                check(a.lo>=idx[o["refs"][0]].hi and b.hi<=idx[o["refs"][1]].lo,"stage-outside")
                bounds = delta(a,b)
                check(bounds[0]>limit,"stage-budget-unproven")
                support = {"finding":n.cause,"bounds":bounds,"limit":limit,"refs":n.stage_refs}
            view = {"note":n.token,"slot":slot,"reviewer":actor,"revision":rev,
                    "parent":n.parent,"label":n.label,"support":support}
            all_digests.append(view)
            heads[slot,actor] = view
            prev = n
    groups = Counter(x["status"] for x in originals.values())
    return {"identity":BASE,"expected":6,"outcomes":originals,"counts":dict(groups),
            "coverage":{"annotated_slots":len({v["slot"] for v in heads.values()}),
                        "supported_stage_claims":sum(v["support"] is not None for v in heads.values())},
            "active":[v for _,v in sorted(heads.items())],"history":all_digests}

def baseline():
    return audit(EVENTS,NOTES)

def independent_grids():
    cases, stages = 0,0
    for x,y,z,w in itertools.product(range(4),repeat=4):
        if x>y or z>w:
            continue
        a,b=event(0,"source",x,y),event(0,"adopt",z+12,w+12)
        ages={j-i for i in range(x,y+1) for j in range(z+12,w+13)}
        actual, interval=outcome(a,b,None)
        exp="timely" if all(p<=DEADLINE for p in ages) else (
            "late" if all(p>DEADLINE for p in ages) else "deadline-ambiguous")
        check(actual==exp and interval==(min(ages),max(ages)),"age-grid")
        cases+=1
    for x,y,z,w in itertools.product(range(3),repeat=4):
        if x>y or z>w:
            continue
        a,b=event(1,"enqueue",x,y),event(1,"start",z+6,w+6)
        exp=all(j-i>Q_BUDGET for i in range(x,y+1) for j in range(z+6,w+7))
        check((delta(a,b)[0]>Q_BUDGET)==exp,"stage-grid")
        stages+=1
    return {"age_intervals":cases,"stage_intervals":stages}

def negatives():
    es,ns=EVENTS,NOTES
    h=lambda n: ns[:1]+(n,)+ns[2:]
    o=lambda e: (e,)+es[1:]
    return [
        ("event-context",o(replace(es[0],epoch=4)),ns),
        ("event-context",o(replace(es[0],identity=BASE[:-1]+("decoded",))),ns),
        ("event-duplicate",es+(es[0],),ns),
        ("event-bounds",o(replace(es[0],lo=1,hi=0)),ns),
        ("missing-source",es[1:],ns),
        ("note-context",es,h(replace(N1,slot=9))),
        ("note-author",es,h(replace(N1,reporter="other"))),
        ("note-duplicate",es,ns+(N0,)),
        ("revision-number",es,h(replace(N1,revision=True))),
        ("revision-gap-or-fork",es,ns[:1]+ns[2:]),
        ("revision-gap-or-fork",es,ns+(replace(N1B,token="fork"),)),
        ("revision-parent",es,ns[:2]+(replace(N1B,parent=N0.token),)+ns[3:]),
        ("endpoint-refs",es,h(replace(N1,endpoint_refs=refs(5,"source","adopt")))),
        ("label-not-supported",es,ns[:4]+(replace(N3,label="discarded"),)+ns[5:]),
        ("orphan-stage-refs",es,h(replace(N1,stage_refs=refs(1,"start","done")))),
        ("cause-scope",es,(replace(N0,cause="queue-over-budget"),)+ns[1:]),
        ("stage-context",es,ns[:2]+(replace(N1B,stage_refs=refs(5,"enqueue","start")),)+ns[3:]),
        ("stage-kinds",es,ns[:2]+(replace(N1B,stage_refs=refs(1,"start","done")),)+ns[3:]),
        ("stage-budget-unproven",es,ns[:2]+(replace(N1B,cause="service-over-budget",
                                                  stage_refs=refs(1,"start","done")),)+ns[3:]),
        ("stage-outside",tuple(replace(e,hi=19) if e.token=="1:start" else e for e in es),ns),
    ]

def report():
    b = baseline()
    check(b["counts"]=={"timely":1,"late":2,"discarded":1,"missing-adoption":1,
                        "deadline-ambiguous":1},"baseline-counts")
    check(b["outcomes"][4]["age"]==(13,15),"ambiguity")
    check(b["coverage"]=={"annotated_slots":6,"supported_stage_claims":2},"coverage")
    check(len(b["active"])==7 and len(b["history"])==8,"history")
    check(audit(reversed(EVENTS),reversed(NOTES))==b,"ordering")
    unreviewed=audit(EVENTS,())["counts"]
    check(unreviewed==b["counts"],"overwrite-originals")
    conflict=audit(EVENTS+(event(0,"discard",12),),())["outcomes"][0]
    check(conflict["status"]=="terminal-conflict","terminal-conflict")
    ordered=audit(tuple(replace(e,lo=28,hi=31) if e.token=="4:adopt" else e
                        for e in EVENTS),())["outcomes"][4]
    check(ordered["status"]=="order-unresolved","uncertain-order")
    checks=[]
    for expected,es,ns in negatives():
        try:
            audit(es,ns)
        except Reject as err:
            check(str(err)==expected,"unexpected rejection")
            checks.append(expected)
        else:
            raise Reject("negative accepted")
    return {"schema":"lv098.v1","baseline":b,"negative_cases":checks,
            "extras":{"unreviewed_unchanged":True,"reversed_order_equivalent":True,
                      "terminal_conflict":conflict,"order_unresolved":ordered},
            "grids":independent_grids()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: annotation.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
