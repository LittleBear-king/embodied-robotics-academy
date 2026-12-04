"""Bounded, offline sequence evidence only; no devices, time API, or media."""
import argparse
import copy
import json

MOD = 1 << 32
OLD, NEW = ("paper-capture",7), ("paper-capture",8)
CASES = ("driver-loss","collector-loss","partial-loss","late","wrap","restart","half-ring",
         "unbounded","alternate")
FACTS = {"driver":(True,False,False), "collector":(True,True,False)}
REJECT = {
    "numeric-cause":(241,"seal-claim"),
    "foreign-proof":(242,"proof-scope"),
    "uncovered-proof":(243,"seal-claim"),
    "conflicting-proof":(244,"proof-conflict"),
    "half-forward":(245,"class-claim"),
    "unbounded-gap":(246,"class-claim"),
    "wrap-as-reset":(247,"class-claim"),
    "restart-as-wrap":(248,"class-claim"),
    "late-as-forward":(249,"class-claim"),
    "stale-adopt":(250,"class-claim"),
    "field-as-duplicate":(251,"class-claim"),
    "replay-as-field":(252,"class-claim"),
    "range-over":(253,"u32"),
    "cross-field-mode":(254,"field-type"),
}


def check(ok,why):
    if not ok:
        raise ValueError(why)


def ev(action, scope=OLD, **data):
    return dict(action=action,scope=scope,**data)


def start(scope=OLD, mode="frame", bound=8):
    return ev("start",scope,mode=mode,bound=bound)


def obs(raw,ticket,kind, scope=OLD, field="FRAME"):
    return ev("frame",scope,raw=raw,ticket=ticket,expect=kind,field=field,index=raw%2,
              stamp=5000,stamp_kind="paper-label")


def seal(holes=None, scope=OLD, fields=()):
    return ev("seal",scope,holes=holes or {},fields=list(fields))


def coverage(stage,*ids):
    return ev("coverage",stage=stage,ids=ids)


def proof(stage,seq):
    return ev("proof",stage=stage,raw=seq,facts=FACTS[stage])


def fixtures(name):
    head = start()
    if name in ("driver-loss","collector-loss","partial-loss"):
        stage = "driver" if name=="driver-loss" else "collector"
        ids = (41,) if name=="partial-loss" else (41,42)
        result = {41:stage,42:"unknown" if name=="partial-loss" else stage}
        return [head,obs(40,"first","FIRST"),obs(43,"last","FORWARD_GAP"),coverage(stage,*ids),
                proof(stage,41),proof(stage,42),seal(result)]
    if name=="late":
        return [head,obs(40,"first","FIRST"),obs(42,"third","FORWARD_GAP"),
                obs(41,"late","LATE_FILL"),obs(43,"fourth","ADVANCE"),seal()]
    if name=="wrap":
        return [head,obs(MOD-2,"a","FIRST"),obs(MOD-1,"b","ADVANCE"),obs(0,"c","WRAP"),
                obs(2,"d","FORWARD_GAP"),seal({1:"unknown"})]
    if name=="restart":
        return [head,obs(MOD-1,"old","FIRST"),seal(),start(NEW),obs(0,"new","FIRST",NEW),
                obs(1,"stale","STALE"),seal(scope=NEW)]
    if name=="half-ring":
        return [head,obs(0,"first","FIRST"),obs(MOD//2,"ambiguous","HALF_RING"),seal()]
    if name=="unbounded":
        return [start(bound=None),obs(40,"first","FIRST"),obs(43,"unknown","UNBOUNDED"),seal()]
    second = obs(7,"same-record","FIELD_PAIR",field="BOTTOM")
    return [start(mode="alternate"),obs(7,"first","FIRST",field="TOP"),second,
            dict(second,expect="DUPLICATE"),obs(8,"next","ADVANCE",field="BOTTOM"),seal(fields=(8,))]


def ring(a,b,mod,bound):
    d = (b-a) % mod
    if d == 0:
        return "SAME_VALUE",d
    if d == mod//2:
        return "HALF_RING",d
    if bound is None:
        return "UNBOUNDED",d
    if not 1 <= d <= bound:
        return "OUTSIDE_BOUND",d
    if d > 1:
        return "FORWARD_GAP",d
    return ("WRAP" if b<a else "ADVANCE"),d


def audit(case,events):
    check(len(events)<=64,"fixture-bound")
    scope = current = None
    state = "START"
    scopes, frames, trace, witnesses = [],[],[],[]
    old_scopes = set()
    counts = dict.fromkeys(("holes","driver","collector","unknown","late","uncertain",
                            "stale","fields","duplicates"),0)

    def snap():
        return {"state":state,"scope":scope,"frontier": current["frontier"] if current else None,
                "pending":sorted(current["holes"]) if current else []}

    for step,e in enumerate(events):
        key, tool = e["scope"],e["action"]
        before = snap()
        note = None
        if tool=="start":
            check(state in ("START","SEALED") and key not in old_scopes
                  and (scope is None or (key[0]==scope[0] and key[1]>scope[1])), "start")
            check(e["mode"] in ("frame","alternate") and
                  (e["bound"] is None or 1<=e["bound"]<=8), "policy-bound")
            scope = key
            current = {"frontier":None,"mode":e["mode"],"bound":e["bound"],"holes":{},
                       "seen":{},"fields":{},"cover":{},"blocked":False}
            state = "OPEN"
        elif tool=="frame":
            raw = e["raw"]
            check(type(raw) is int and 0 <= raw < MOD,"u32")
            d = None
            if key!=scope:
                check(key in old_scopes and state=="OPEN","frame-scope")
                label = "STALE"; counts["stale"] += 1
            else:
                check(state=="OPEN","frame-order")
                c = current
                field = e["field"]
                check(field in (("FRAME",) if c["mode"]=="frame" else ("TOP","BOTTOM")),"field-type")
                witness = (raw,field,e["index"],e["stamp"],e["stamp_kind"])
                seen = c["seen"]
                f = c["fields"]
                advance = False
                if e["ticket"] in seen:
                    check(seen[e["ticket"]]==witness,"identity-conflict")
                    label = "DUPLICATE"; counts["duplicates"] += 1
                elif c["blocked"]:
                    label = "UNRESOLVED"; counts["uncertain"] += 1
                elif c["frontier"] is None:
                    label,advance = "FIRST",True
                elif raw in c["holes"]:
                    check(c["holes"][raw]=="unknown","late-proof-conflict")
                    del c["holes"][raw]
                    label = "LATE_FILL"; counts["late"] += 1
                elif c["mode"]=="alternate" and raw in f and field not in f[raw]:
                    label = "FIELD_PAIR"
                else:
                    label,d = ring(c["frontier"],raw,MOD,c["bound"])
                    if label in ("ADVANCE","WRAP","FORWARD_GAP"):
                        for j in range(1,d):
                            c["holes"][(c["frontier"]+j)%MOD] = "unknown"
                        advance = True
                    else:
                        c["blocked"] = True
                        counts["uncertain"] += 1
                seen[e["ticket"]] = witness
                if advance:
                    c["frontier"] = raw
                if advance or label in ("FIELD_PAIR","LATE_FILL"):
                    f.setdefault(raw,set()).add(field)
            check(label==e["expect"],"class-claim")
            frames.append({**{k:e[k] for k in ("scope","ticket","index","stamp","stamp_kind","field","raw")},
                           "step":step,"kind":label,"delta":d})
        elif tool in ("coverage","proof"):
            check(state=="OPEN" and key==scope,"proof-scope")
            stage, holes = e["stage"],current["holes"]
            check(stage in FACTS,"proof-stage")
            cov = current["cover"].setdefault(stage,set())
            if tool=="coverage":
                check(e["ids"] and set(e["ids"])<=holes.keys(),"cover-ids")
                cov.update(e["ids"]); note = "bounded-coverage"
            else:
                seq = e["raw"]
                check(seq in holes and e["facts"]==FACTS[stage],"proof-shape")
                if seq in cov:
                    check(holes[seq] in ("unknown",stage),"proof-conflict")
                    holes[seq] = stage
                    note = "attributed"
                else:
                    note = "outside-coverage"
                witnesses.append(dict(step=step,scope=scope,raw=seq,stage=stage,note=note))
        elif tool=="seal":
            check(state=="OPEN" and key==scope, "seal-scope")
            c = current
            holes = c["holes"]
            incomplete = sorted(k for k,v in c["fields"].items()
                                if c["mode"]=="alternate" and len(v)!=2)
            check(holes==e["holes"] and incomplete==e["fields"], "seal-claim")
            scopes.append(dict(scope=scope,mode=c["mode"],bound=c["bound"],holes=dict(holes),
                               incomplete_fields=incomplete))
            counts["holes"] += len(holes)
            counts["fields"] += len(incomplete)
            for val in holes.values():
                counts[val] += 1
            old_scopes.add(scope)
            state = "SEALED"
        else:
            raise ValueError("unknown-action")
        trace.append(dict(step=step,action=tool,before=before,after=snap(),note=note))
    check(state=="SEALED","unsealed")
    return dict(case=case,counts=counts,frames=frames,trace=trace,scopes=scopes,
                witnesses=witnesses,raw_steps=events)


def altered(name):
    case = {"foreign-proof":"driver-loss","uncovered-proof":"partial-loss",
            "conflicting-proof":"driver-loss","half-forward":"half-ring","unbounded-gap":"unbounded",
            "wrap-as-reset":"wrap","restart-as-wrap":"restart","late-as-forward":"late",
            "stale-adopt":"restart","field-as-duplicate":"alternate",
            "replay-as-field":"alternate"}.get(name,"wrap")
    e = copy.deepcopy(fixtures(case))
    if name == "numeric-cause":
        e[-1]["holes"][1] = "driver"
    elif name == "foreign-proof":
        e[4]["scope"] = NEW
    elif name == "uncovered-proof":
        e[-1]["holes"][42] = "collector"
    elif name == "conflicting-proof":
        e[-1:-1] = [coverage("collector",41),proof("collector",41)]
    elif name in ("half-forward","unbounded-gap"):
        e[2]["expect"] = "FORWARD_GAP"
    elif name == "wrap-as-reset":
        e[3]["expect"] = "FIRST"
    elif name == "restart-as-wrap":
        e[4]["expect"] = "WRAP"
    elif name == "late-as-forward":
        e[3]["expect"] = "ADVANCE"
    elif name == "stale-adopt":
        e[5]["expect"] = "ADVANCE"
    elif name == "field-as-duplicate":
        e[2]["expect"] = "DUPLICATE"
    elif name == "replay-as-field":
        e[3]["expect"] = "FIELD_PAIR"
    elif name == "range-over":
        e[1]["raw"] = MOD
    elif name == "cross-field-mode":
        e[1]["field"] = "TOP"
    return case,e


def sweep():
    tested = 0
    for size in (4,8,16,32,64):
        bound = min(4,size//2-1)
        for a in range(size):
            path = list(range(a,size))+list(range(a))
            for pos,b in enumerate(path):
                oracle = ("SAME_VALUE" if pos==0 else "HALF_RING" if pos==size//2
                          else ("WRAP" if a==size-1 else "ADVANCE") if pos==1
                          else "FORWARD_GAP" if pos<=bound else "OUTSIDE_BOUND")
                check(ring(a,b,size,bound)==(oracle,pos),"sweep")
                tested += 1
    return tested


def main():
    p = argparse.ArgumentParser(description=__doc__)
    fields = p.add_mutually_exclusive_group()
    fields.add_argument("--evidence",action="store_true")
    fields.add_argument("--sweep",action="store_true")
    fields.add_argument("--reject",choices=REJECT)
    opt = p.parse_args()
    if opt.sweep:
        print(f"PASS small-ring-sweep pairs={sweep()}")
        return 0
    if opt.reject:
        status,reason = REJECT[opt.reject]
        try:
            audit(*altered(opt.reject))
        except ValueError as err:
            check(str(err)==reason,"unexpected-rejection:"+str(err))
            print("REJECT",opt.reject)
            return status
        raise ValueError("unexpected-acceptance")
    runs = [audit(name,fixtures(name)) for name in CASES]
    if opt.evidence:
        print(json.dumps({"schema":"offline-v4l2-sequence-v1","modulus":MOD,"runs":runs},
                         sort_keys=True,indent=2))
    else:
        for r in runs:
            print("PASS",r["case"]," ".join(f"{k}={v}" for k,v in r["counts"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
