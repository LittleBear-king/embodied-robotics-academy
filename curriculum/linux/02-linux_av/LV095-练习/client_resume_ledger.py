"""Finite resumption evidence. No connection, filesystem data, or host clock."""
import dataclasses as dc
import hashlib
import itertools
import json
import sys

SCOPE, CLIENT, ATTEMPT = "logical-preview", "viewer-r", 2
CHANGES = {7:(2,3,5,7,11,13,17,19), 8:(23,29,31)}
NEGATIVES = """wrong_scope wrong_client wrong_checkpoint_role wrong_checkpoint_gen
wrong_checkpoint_seal wrong_checkpoint_sum wrong_checkpoint_range wrong_policy bad_window
wrong_offer_scope wrong_offer_epoch old_offer_attempt wrong_snapshot_scope wrong_snapshot_gen
wrong_snapshot_bound wrong_snapshot_seal wrong_snapshot_sum wrong_delivery_scope
wrong_delivery_epoch wrong_delivery_attempt wrong_delivery_id wrong_delivery_kind
wrong_delivery_value unoffered_delivery duplicate_or_missing_plan""".split()


@dc.dataclass(frozen=True)
class Checkpoint:
    scope: str
    client: str
    epoch: int
    upto: int
    state: int
    role: str
    base: int | None
    seal: str


@dc.dataclass(frozen=True)
class Offer:
    scope: str
    epoch: int
    attempt: int
    lo: int
    hi: int
    retained: tuple


@dc.dataclass(frozen=True)
class Snapshot:
    scope: str
    epoch: int
    upto: int
    state: int
    seal: str


@dc.dataclass(frozen=True)
class Delivery:
    scope: str
    epoch: int
    attempt: int
    seq: int
    kind: str
    value: int


@dc.dataclass(frozen=True)
class Plan:
    path: str
    start: int | None = None
    pinned_high: int | None = None
    skip: tuple | None = None
    base: Snapshot | None = None


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def seal(*parts):
    return hashlib.sha256(json.dumps(parts,separators=(",",":")).encode()).hexdigest()


def checkpoint(epoch, n, value=None, base=None):
    state=sum(CHANGES[epoch][:n+1]) if value is None else value
    role="application-commit"
    return Checkpoint(SCOPE,CLIENT,epoch,n,state,role,base,seal(SCOPE,CLIENT,epoch,n,state,role,base))


def snapshot(epoch,n):
    state=sum(CHANGES[epoch][:n+1])
    return Snapshot(SCOPE,epoch,n,state,seal("snapshot",SCOPE,epoch,n,state))


def offer(epoch,l,h):
    return Offer(SCOPE,epoch,ATTEMPT,l,h,tuple(range(l,h+1)))


def delivery(epoch,n,attempt=ATTEMPT):
    return Delivery(SCOPE,epoch,attempt,n,"delta",CHANGES[epoch][n])


def verify_checkpoint(c):
    need(c.scope==SCOPE,"wrong_scope")
    need(c.client==CLIENT,"wrong_client")
    need(c.role=="application-commit","wrong_checkpoint_role")
    need(type(c.epoch) is int and c.epoch in CHANGES,"wrong_checkpoint_gen")
    need(type(c.upto) is int and -1<=c.upto<len(CHANGES[c.epoch]),"wrong_checkpoint_range")
    need(c.base is None or type(c.base) is int and 0<=c.base<=c.upto,"wrong_checkpoint_range")
    need(type(c.state) is int and c.state==sum(CHANGES[c.epoch][:c.upto+1]),"wrong_checkpoint_sum")
    need(c.seal==seal(c.scope,c.client,c.epoch,c.upto,c.state,c.role,c.base),"wrong_checkpoint_seal")


def verify_offer(o):
    need(o.scope==SCOPE,"wrong_offer_scope")
    need(type(o.epoch) is int and o.epoch in CHANGES,"wrong_offer_epoch")
    need(type(o.attempt) is int and o.attempt==ATTEMPT,"old_offer_attempt")
    need(type(o.lo) is int and type(o.hi) is int and 0<=o.lo<=o.hi<len(CHANGES[o.epoch]),"bad_window")
    need(o.retained==tuple(range(o.lo,o.hi+1)),"duplicate_or_missing_plan")


def verify_snapshot(s,o):
    need(s.scope==SCOPE,"wrong_snapshot_scope")
    need(s.epoch==o.epoch,"wrong_snapshot_gen")
    need(type(s.upto) is int and 0<=s.upto<=o.hi,"wrong_snapshot_bound")
    need(type(s.state) is int and s.state==sum(CHANGES[s.epoch][:s.upto+1]),"wrong_snapshot_sum")
    need(s.seal==seal("snapshot",s.scope,s.epoch,s.upto,s.state),"wrong_snapshot_seal")


def negotiate(c,o,policy="strict",s=None,link=True):
    need(policy in ("strict","state_snapshot"),"wrong_policy")
    if c is not None:
        verify_checkpoint(c)
    if not link:
        return Plan("LINK_NOT_READY")
    verify_offer(o)
    if c is None:
        return Plan("UNPROVEN_CHECKPOINT")
    next_=c.upto+1
    changed=c.epoch!=o.epoch
    if not changed:
        if c.upto>o.hi:
            return Plan("CURSOR_AHEAD",pinned_high=o.hi)
        if c.upto==o.hi:
            return Plan("AT_TIP",pinned_high=o.hi)
        if o.lo<=next_:
            return Plan("EXACT",next_,o.hi)
    if policy=="strict":
        return Plan("EPOCH_CHANGED" if changed else "HISTORY_UNAVAILABLE",pinned_high=o.hi)
    if s is None:
        return Plan("WAIT_SNAPSHOT",pinned_high=o.hi)
    verify_snapshot(s,o)
    base=s.upto+1
    if base<o.lo or (not changed and s.upto<c.upto):
        return Plan("WAIT_SNAPSHOT",pinned_high=o.hi)
    skip=None if changed else (next_,base)
    return Plan("EPOCH_REBASED" if changed else "STATE_REBASED",base,o.hi,skip,s)


def adopt(c,o,e):
    need(e.scope==SCOPE,"wrong_delivery_scope")
    need(type(e.attempt) is int and e.attempt in (ATTEMPT-1,ATTEMPT),"wrong_delivery_attempt")
    if e.attempt!=o.attempt:
        return "STALE_ATTEMPT",c
    need(e.epoch==c.epoch==o.epoch,"wrong_delivery_epoch")
    need(type(e.seq) is int and 0<=e.seq<len(CHANGES[e.epoch]),"wrong_delivery_id")
    need(e.kind=="delta","wrong_delivery_kind")
    need(type(e.value) is int and e.value==CHANGES[e.epoch][e.seq],"wrong_delivery_value")
    need(e.seq in o.retained,"unoffered_delivery")
    if e.seq<=c.upto:
        return "DUPLICATE",c
    if e.seq!=c.upto+1:
        return "OUT_OF_ORDER",c
    after=checkpoint(c.epoch,e.seq,c.state+e.value,c.base)
    verify_checkpoint(after)
    return "APPLIED",after


def run(c,o,policy="strict",s=None,link=True,deliveries=None,transport_seen=None,later=None):
    p=negotiate(c,o,policy,s,link)
    a=c
    trace=[]
    if p.base is not None:
        a=checkpoint(p.base.epoch,p.base.upto,p.base.state,p.base.upto)
        verify_checkpoint(a)
    applied=[]
    if p.start is not None:
        if deliveries is None:
            deliveries=[delivery(o.epoch,i) for i in range(p.start,p.pinned_high+1)]
        for item in deliveries:
            flag,a=adopt(a,o,item)
            trace.append([item.attempt,item.seq,flag])
            if flag=="APPLIED":
                applied.append(item.seq)
    achieved=(p.path in ("EXACT","STATE_REBASED","EPOCH_REBASED","AT_TIP") and
              a is not None and a.epoch==o.epoch and a.upto==p.pinned_high)
    return {"path":p.path,"start":p.start,"pinned_high":p.pinned_high,"skip":p.skip,
            "snapshot_base":None if p.base is None else p.base.upto,
            "link_ready":link,"transport_seen":transport_seen,
            "final_epoch":None if a is None else a.epoch,"final_checkpoint":None if a is None else a.upto,
            "state":None if a is None else a.state,"applied":applied,"trace":trace,
            "checkpoint_basis":None if a is None else ["prefix" if a.base is None else "snapshot",a.base],
            "pinned_satisfied":achieved,"fresh_application":bool(applied),
            "later_lag":None if later is None or not achieved else later-a.upto}


def fault_models():
    c=checkpoint(7,1)
    o=offer(7,2,6)
    _,a=adopt(c,o,delivery(7,2))
    # Independent arithmetic for the intentionally split implementation, not a supported checkpoint.
    first_effect=a.state
    first_marker=a.upto
    worlds={"atomic_before":(c.state,c.upto),"atomic_after":(a.state,a.upto),
            "split_effect_first":(first_effect,c.upto),"split_cursor_first":(c.state,first_marker)}
    return {k:[n,i,n+(CHANGES[7][2] if i<2 else 0)] for k,(n,i) in worlds.items()}


def grids():
    nw,ns,no=0,0,0
    for lo in range(7):
        for hi in range(lo,7):
            for upto in range(-1,7):
                p=negotiate(checkpoint(7,upto),offer(7,lo,hi))
                wanted=("CURSOR_AHEAD" if upto>hi else "AT_TIP" if upto==hi else
                        "HISTORY_UNAVAILABLE" if upto+1 not in range(lo,hi+1) else "EXACT")
                need(p.path==wanted,"window grid")
                nw+=1
    for lo,base in itertools.product(range(3,7),range(7)):
        p=negotiate(checkpoint(7,1),offer(7,lo,6),"state_snapshot",snapshot(7,base))
        available=tuple(range(lo,7))
        wanted="STATE_REBASED" if base>=1 and all(x in available for x in range(base+1,7)) else "WAIT_SNAPSHOT"
        need(p.path==wanted,"snapshot grid")
        ns+=1
    for order in itertools.permutations(range(2,6)):
        o=offer(7,2,6)
        a=checkpoint(7,1)
        for i in order:
            _,a=adopt(a,o,delivery(7,i))
        bound=1
        for i in order:
            if i-bound==1:
                bound=i
        need((a.upto,a.state)==(bound,sum(CHANGES[7][:bound+1])),"prefix grid")
        for i in range(2,6):
            _,a=adopt(a,o,delivery(7,i))
        need((a.upto,a.state)==(5,41),"replayed order")
        no+=1
    return {"windows":nw,"snapshots":ns,"orderings":no}


def evidence():
    c=checkpoint(7,1)
    at6=checkpoint(7,6)
    good=offer(7,2,6)
    expired=offer(7,5,6)
    other=offer(8,2,2)
    burst=[delivery(7,2,1),delivery(7,3),delivery(7,2),delivery(7,2)]+[delivery(7,i) for i in range(3,7)]
    runs={"link_down":run(c,good,link=False),"no_checkpoint":run(None,good,transport_seen=4),
          "exact":run(c,good,deliveries=burst,transport_seen=4,later=7),
          "strict_expired":run(c,expired),"snapshot":run(c,expired,"state_snapshot",snapshot(7,4)),
          "snapshot_too_old":run(c,expired,"state_snapshot",snapshot(7,3)),
          "epoch_strict":run(c,other),"epoch_snapshot":run(c,other,"state_snapshot",snapshot(8,1)),
          "at_tip":run(at6,good),"cursor_ahead":run(at6,offer(7,2,4))}
    return {"scope":[SCOPE,CLIENT],"resume":runs,"commit_faults":fault_models(),
            "server_ack_in_fault_examples":1,"grids":grids()}


def reject(name):
    c=checkpoint(7,1)
    o=offer(7,2,6)
    expiry=offer(7,5,6)
    s=snapshot(7,4)
    msg=delivery(7,2)
    checkpoints={"wrong_scope":{"scope":"other"},"wrong_client":{"client":"other"},
                 "wrong_checkpoint_role":{"role":"transport-receipt"},"wrong_checkpoint_gen":{"epoch":6},
                 "wrong_checkpoint_seal":{"seal":"changed"},"wrong_checkpoint_sum":{"state":99},
                 "wrong_checkpoint_range":{"upto":9}}
    offers={"bad_window":{"lo":7},"wrong_offer_scope":{"scope":"other"},
            "wrong_offer_epoch":{"epoch":6},"old_offer_attempt":{"attempt":1},
            "duplicate_or_missing_plan":{"retained":(2,3,3,5,6)}}
    snapshots={"wrong_snapshot_scope":{"scope":"other"},"wrong_snapshot_gen":{"epoch":8},
               "wrong_snapshot_bound":{"upto":7},"wrong_snapshot_seal":{"seal":"changed"},
               "wrong_snapshot_sum":{"state":55}}
    deliveries={"wrong_delivery_scope":{"scope":"other"},"wrong_delivery_epoch":{"epoch":8},
                "wrong_delivery_attempt":{"attempt":9},"wrong_delivery_id":{"seq":8},
                "wrong_delivery_kind":{"kind":"state"},"wrong_delivery_value":{"value":999}}
    try:
        if name in checkpoints:
            negotiate(dc.replace(c,**checkpoints[name]),o)
        elif name in offers:
            negotiate(c,dc.replace(o,**offers[name]))
        elif name in snapshots:
            negotiate(c,expiry,"state_snapshot",dc.replace(s,**snapshots[name]))
        elif name in deliveries:
            adopt(c,o,dc.replace(msg,**deliveries[name]))
        elif name=="unoffered_delivery":
            adopt(c,o,delivery(7,7))
        elif name=="wrong_policy":
            negotiate(c,o,"guess")
    except ValueError as exc:
        if str(exc)==name:
            print("REJECT "+name)
            return 231+NEGATIVES.index(name)
        raise
    raise RuntimeError("negative accepted "+name)


if __name__=="__main__":
    args=sys.argv[1:]
    if args==["--evidence"]:
        print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
    elif len(args)==2 and args[0]=="--reject" and args[1] in NEGATIVES:
        raise SystemExit(reject(args[1]))
    else:
        raise SystemExit("usage: --evidence | --reject NAME")
