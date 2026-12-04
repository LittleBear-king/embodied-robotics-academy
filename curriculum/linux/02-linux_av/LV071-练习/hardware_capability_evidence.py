"""Pure fixture: no runtime probing, devices, media, time source or sockets."""
import argparse
from dataclasses import dataclass, replace
from itertools import product
import json
import sys


class Invalid(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Invalid(reason)


STAGES=("build","access","runtime","offer","config","submit","output","consume")
WHEN=(1,3,5,8,11,15,23,28)
CLOCK_CUTOFF=30
TOTAL_DEADLINE=70
FIRST_LIMIT=50
MIN_FPS=30
CONTEXT=("container-red","app-build-K","driver-D","adapter-A","fixture-blue")
GEN=7
WORK=("encode","H264-high","NV12",1920,1080,30)
IDS=("F1","F2","F3")
SCOPE_LIMIT="this-context-this-generation-this-contract"


@dataclass(frozen=True)
class Receipt:
    stage: str
    seen: int
    state: str = "yes"
    detail: str | None = None
    context: tuple = CONTEXT
    generation: int = GEN
    work: tuple = WORK
    ids: tuple = ()
    first_ms: int | None = None
    fps: int | None = None
    drained: bool = False


@dataclass(frozen=True)
class Backup:
    allowed: bool = True
    same_semantics: bool = True
    allow_system_copy: bool = True
    released: bool = True
    generation: int = 8
    cleanup_ms: int = 7
    setup_ms: int = 13
    first_ms: int = 20
    fps: int = 30


BASE=tuple(Receipt(s,h,ids=IDS if s in ("submit","output","consume") else (),
                   first_ms=42 if s=="consume" else None,fps=30 if s=="consume" else None,
                   drained=s=="output") for s,h in zip(STAGES,WHEN))
BACKUP=Backup()


def change(stage, detail, state="no"):
    i=STAGES.index(stage)
    return (*BASE[:i],replace(BASE[i],state=state,detail=detail,ids=(),drained=False))


def matches(receipts,h):
    reasons={"context":0,"generation":0,"tuple":0,"future":0}
    current={}
    for r in receipts:
        need(r.stage in STAGES and r.state in ("yes","no","transient"),"invalid_receipt_shape")
        if r.context!=CONTEXT:
            reasons["context"]+=1
        elif r.generation!=GEN:
            reasons["generation"]+=1
        elif r.work!=WORK:
            reasons["tuple"]+=1
        elif r.seen>h:
            reasons["future"]+=1
        else:
            need(r.stage not in current,"duplicate_current_receipt")
            current[r.stage]=r
    return current,reasons


def prefix(current):
    out=[]
    for stage in STAGES:
        p=current.get(stage)
        if p is None or p.state!="yes":
            break
        out.append(stage)
    return out


def fallback(b,h):
    first=b.cleanup_ms+b.setup_ms+b.first_ms
    remaining=max(0,TOTAL_DEADLINE-h)
    checks=(
        (b.allowed,"fallback_forbidden"),
        (b.same_semantics,"fallback_semantics"),
        (b.allow_system_copy,"fallback_surface_contract"),
        (b.released and b.generation>GEN,"old_path_not_released"),
        (first<=min(FIRST_LIMIT,remaining),"fallback_deadline"),
        (b.fps>=MIN_FPS,"fallback_throughput"),
    )
    reason=next((why for good,why in checks if not good),None)
    proof={"cleanup_ms":b.cleanup_ms,"setup_ms":b.setup_ms,"first_ms":b.first_ms,
           "first_total_ms":first,"available_ms":remaining,"proof_generation":b.generation,
           "throughput_fps":b.fps,"new-generation":b.generation>GEN}
    return reason,proof


def evaluate(id, receipts=BASE, backup=BACKUP, h=30, environment=None, delivery=None):
    current,filtered=matches(receipts,h)
    linked=prefix(current)
    first_missing=STAGES[len(linked)] if len(linked)<len(STAGES) else None
    detail=None
    if first_missing is not None:
        stop=current.get(first_missing)
        detail=stop.detail if stop else None
        state="unknown" if stop is None else "transient" if stop.state=="transient" else "failed"
        boundary=first_missing
    else:
        state,boundary="proved","consume"
    local=None
    if "output" in linked:
        offered=current["submit"].ids
        output=current["output"]
        need(len(set(output.ids))==len(output.ids) and set(output.ids)<=set(offered),
             "output_identity_mismatch")
        local=len(output.ids)
        if not local:
            linked=[s for s in linked if s not in ("output","consume")]
            state,boundary,detail=("failed" if output.drained else "unknown",
                                   "output","drained_without_output" if output.drained else None)
        elif "consume" in linked:
            sink=current["consume"]
            if set(sink.ids)!=set(output.ids) or len(sink.ids)!=len(output.ids):
                linked.remove("consume")
                state,boundary,detail="local-proved","consume","delivery_unresolved"
            elif sink.first_ms is None or sink.fps is None or sink.first_ms>FIRST_LIMIT or sink.fps<MIN_FPS:
                linked.remove("consume")
                state,boundary,detail="local-proved","consume","consumer_budget"
        else:
            state,boundary,detail="local-proved","consume",detail or "delivery_unresolved"
    fb=None
    if state=="proved":
        action,reason="hardware","same_context_consumed"
    elif state=="local-proved":
        action,reason="inspect-downstream",detail
    elif state=="transient" and h<CLOCK_CUTOFF:
        action,reason="retry","bounded_retry"
    elif state=="unknown" and h<CLOCK_CUTOFF:
        action,reason="wait","evidence_window_open"
    else:
        why,fb=fallback(backup,h)
        action,reason=("software","fallback_approved") if why is None else ("blocked",why)
    unlinked=([] if boundary in linked else
              [s for s in STAGES[STAGES.index(boundary)+1:] if s in current and s not in linked])
    return {"id":id,"context":CONTEXT,"generation":GEN,"work":WORK,
            "scope":SCOPE_LIMIT,"horizon":h,"boundary":boundary,
            "hardware":state,"action":action,"reason":reason,"failure_detail":detail,
            "linked":linked,"unlinked":unlinked,"filtered":filtered,"local_output":local,
            "visible_receipts":[{"stage":s,"seen":r.seen,"state":r.state,
                                 "detail":r.detail,"ids":r.ids,"drained":r.drained,
                                 "first_ms":r.first_ms,"fps":r.fps}
                                for s in STAGES if (r:=current.get(s)) is not None],
            "environment":environment,"delivery":delivery,"fallback":fb,"software_dispatched":False}


def node(report_has_node_mask, whole, node_specific):
    return sorted(node_specific if report_has_node_mask else whole)


def node_cases():
    whole={"capture","m2m"}
    specific={"capture"}
    flagged=node(True,whole,specific)
    legacy=node(False,whole,specific)
    return {"flagged_selected":flagged,"legacy_selected":legacy,
            "flagged_has_m2m":"m2m" in flagged,"legacy_has_m2m":"m2m" in legacy}


def bandwidth():
    payload=1920*1080*3//2
    return {"payload_bytes":payload,"read_write_bytes_per_copy":2*payload,
            "logical_bytes_per_second":30*2*payload,"fps":30}


def cases():
    no_lib=change("runtime","encode_library_not_exposed")
    busy=change("config","session_capacity_busy","transient")
    none=BASE[:6]
    return (
        evaluate("full"),
        evaluate("library",no_lib,environment={"utility_seen":True,"declared_caps":("compute","utility"),
                                               "encode_library_present":False}),
        evaluate("build",change("build","component_not_in_this_build"),replace(BACKUP,allowed=False)),
        evaluate("access",change("access","permission_denied_for_this_context")),
        evaluate("wrong-direction",(*BASE[:3],replace(BASE[3],work=("decode",*WORK[1:])))),
        evaluate("unsupported-profile",change("offer","explicit_profile_rejection")),
        evaluate("busy-early",busy,h=12),
        evaluate("busy-cutoff",busy),
        evaluate("only-submit",none,replace(BACKUP,released=False)),
        evaluate("drained-zero",(*none,replace(BASE[6],ids=()))),
        evaluate("stale",(*none,replace(BASE[6],generation=6))),
        evaluate("other-context",(*none,replace(BASE[6],context=("container-other",*CONTEXT[1:])))),
        evaluate("signaled-only",BASE[:7],delivery={"signaled":True,"app_sent":None,"remote_decoded":0}),
        evaluate("hardware-only",no_lib,replace(BACKUP,allowed=False)),
        evaluate("late-software",no_lib,replace(BACKUP,first_ms=21)),
        evaluate("slow-software",no_lib,replace(BACKUP,fps=29)),
        evaluate("semantic-change",no_lib,replace(BACKUP,same_semantics=False)),
        evaluate("copy-forbidden",no_lib,replace(BACKUP,allow_system_copy=False)),
        evaluate("consumer-budget",(*BASE[:7],replace(BASE[7],first_ms=51))),
        evaluate("early-unknown",none,h=20),
        evaluate("future-output",BASE,h=20),
        evaluate("unbound-output",(*BASE[:4],*BASE[5:])),
    )


def grid():
    p=f=0
    for keys in product((False,True),repeat=8):
        rs={stage:r for stage,r,ok in zip(STAGES,BASE,keys) if ok}
        missing=[i for i,x in enumerate(keys) if not x]
        length=min(missing) if missing else 8
        need(prefix(rs)==list(STAGES[:length]),"prefix_oracle")
        p+=1
    for flags in product((False,True),repeat=6):
        a,s,c,r,t,v=flags
        b=Backup(a,s,c,r,8,7,13,20 if t else 31,30 if v else 29)
        for h in (29,30,31):
            allowed=fallback(b,h)[0] is None
            need(allowed==(all(flags) and h<=30),"fallback_oracle")
            f+=1
    return {"stage_masks":p,"fallback_thresholds":f}


def evidence():
    return {"cases":cases(),"bandwidth":bandwidth(),"node_masks":node_cases(),"grids":grid(),
            "contract":{"attempt_cutoff":CLOCK_CUTOFF,"overall_deadline":TOTAL_DEADLINE,
                        "maximum_fallback_phase_ms":FIRST_LIMIT,"requested_fps":MIN_FPS,"stages":STAGES}}


REJECTIONS={
    "build-is-usable":(241,"runtime_claim_mismatch"),"utility-is-video":(242,"runtime_claim_mismatch"),
    "device-union-as-node":(243,"node_scope_mismatch"),"deny-is-global-absence":(244,"scope_overclaim"),
    "wrong-direction-is-proof":(245,"tuple_scope_mismatch"),"stale-is-proof":(246,"generation_scope_mismatch"),
    "foreign-is-proof":(247,"context_scope_mismatch"),"submit-is-output":(248,"stage_claim_mismatch"),
    "signal-is-output":(249,"delivery_claim_mismatch"),"ignore-old-owner":(250,"fallback_ownership_mismatch"),
    "silently-change-profile":(251,"fallback_contract_mismatch"),"miss-deadline":(252,"fallback_deadline_mismatch"),
    "undersupply-fps":(253,"fallback_throughput_mismatch"),"copy-forbidden":(254,"fallback_permission_mismatch"),
    "duplicate-stage":(239,"duplicate_current_receipt"),
    "future-is-current":(240,"horizon_scope_mismatch"),
}


def reject(name):
    rows={s["id"]:s for s in cases()}
    if name=="build-is-usable":
        need(evaluate("build-claim",BASE[:1],h=2)["hardware"]=="proved","runtime_claim_mismatch")
    elif name=="utility-is-video":
        need(rows["library"]["environment"]["utility_seen"] and rows["library"]["hardware"]=="proved",
             "runtime_claim_mismatch")
    elif name=="device-union-as-node":
        d=node_cases()
        need(d["flagged_has_m2m"]==d["legacy_has_m2m"],"node_scope_mismatch")
    elif name=="deny-is-global-absence":
        need(rows["access"]["scope"]=="global-hardware-absence","scope_overclaim")
    elif name=="wrong-direction-is-proof":
        need("offer" in rows["wrong-direction"]["linked"],"tuple_scope_mismatch")
    elif name in ("stale-is-proof","foreign-is-proof"):
        k="stale" if name=="stale-is-proof" else "other-context"
        need(rows[k]["local_output"]==3, "generation_scope_mismatch" if k=="stale" else "context_scope_mismatch")
    elif name=="submit-is-output":
        need(rows["only-submit"]["local_output"]==3,"stage_claim_mismatch")
    elif name=="signal-is-output":
        need(rows["signaled-only"]["hardware"]=="proved","delivery_claim_mismatch")
    elif name=="ignore-old-owner":
        need(rows["only-submit"]["action"]=="software","fallback_ownership_mismatch")
    elif name=="silently-change-profile":
        need(rows["semantic-change"]["action"]=="software","fallback_contract_mismatch")
    elif name=="miss-deadline":
        need(rows["late-software"]["action"]=="software","fallback_deadline_mismatch")
    elif name=="undersupply-fps":
        need(rows["slow-software"]["action"]=="software","fallback_throughput_mismatch")
    elif name=="copy-forbidden":
        need(rows["copy-forbidden"]["action"]=="software","fallback_permission_mismatch")
    elif name=="future-is-current":
        need(rows["future-output"]["local_output"]==3,"horizon_scope_mismatch")
    else:
        evaluate("duplicate",(*BASE,BASE[0]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--reject",choices=REJECTIONS)
    args=p.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
            return 0
        reject(args.reject)
    except Invalid as exc:
        if args.reject:
            code,why=REJECTIONS[args.reject]
            if str(exc)==why:
                print(f"{args.reject}: {exc}",file=sys.stderr)
                return code
        print(f"UNVERIFIED: {exc}",file=sys.stderr)
        return 70
    print("UNVERIFIED: bad claim was not rejected",file=sys.stderr)
    return 70


if __name__=="__main__":
    sys.exit(main())
