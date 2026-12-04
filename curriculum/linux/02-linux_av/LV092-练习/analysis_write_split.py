"""Split two finite, synthetic branches; the archive is a bytes dictionary, not I/O."""
import hashlib
import itertools
import json
import sys
from typing import NamedTuple

SCOPE, GEN = "streamforge-lab", 4
BRANCHES = ("A","W")
KINDS = ("data","data","data","gap","data","data","unknown","end")
INDEX = tuple(range(len(KINDS)))
ROLE = {"A":"analysis-result","W":"model-append-receipt"}
STATES = ("proved","coupled_block","full_block","allowed_drop","queued","active","unverified")
OPTIONAL = {4,5}
NEGATIVES = """duplicate_plan missing_plan wrong_plan_kind wrong_scope old_generation
bad_capacity invalid_latency wrong_cutoff wrong_rule duplicate_ack wrong_branch
wrong_ack_scope old_ack_generation unknown_ack wrong_digest wrong_endpoint early_ack
late_ack unowned_ack unexpected_optional overlap_state missing_terminal forged_prefix
wrong_finish_shape wrong_payload""".split()


class Item(NamedTuple):
    id: int
    source: str
    generation: int
    kind: str
    payload: tuple


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def make_plan():
    return [Item(i,SCOPE,GEN,k,(i,i+1,i+3,i+4) if k=="data" else ()) for i,k in enumerate(KINDS)]


def validate_plan(plan):
    ids=[p.id for p in plan]
    need(len(ids)==len(set(ids)),"duplicate_plan")
    need(tuple(ids)==INDEX,"missing_plan")
    for p in plan:
        need(p.source==SCOPE,"wrong_scope")
        need(p.generation==GEN,"old_generation")
        need(p.kind==KINDS[p.id],"wrong_plan_kind")
        if p.kind=="data":
            need(type(p.payload) is tuple and len(p.payload)==4 and
                 all(type(x) is int and 0<=x<=255 for x in p.payload),"wrong_payload")
        else:
            need(p.payload==(),"wrong_payload")


def options(mode,caps,durations,cutoff):
    need(mode in ("joint","split"),"wrong_rule")
    need(len(caps)==2 and all(type(x) is int and x>=1 for x in caps),"bad_capacity")
    need(all(b in BRANCHES and i in INDEX and type(v) is int and v>0
             for (b,i),v in durations.items()),"invalid_latency")
    need(type(cutoff) is int and cutoff>=INDEX[-1],"wrong_cutoff")


def line(p):
    return (json.dumps(dict(p._asdict()),sort_keys=True,separators=(",",":"))+"\n").encode()


def receipt(p,branch,tick):
    return (branch,p.id,p.source,p.generation,ROLE[branch],hashlib.sha256(line(p)).hexdigest(),tick)


def verify_receipts(rows,plans,completions,cutoff):
    proof={}
    for branch,i,source,gen,role,fingerprint,tick in rows:
        need(branch in BRANCHES,"wrong_branch")
        need(i in INDEX,"unknown_ack")
        need(source==SCOPE,"wrong_ack_scope")
        need(gen==GEN,"old_ack_generation")
        need(role==ROLE[branch],"wrong_endpoint")
        need(fingerprint==hashlib.sha256(line(plans[i])).hexdigest(),"wrong_digest")
        key=(branch,i)
        need(key not in proof,"duplicate_ack")
        need(type(tick) is int,"wrong_finish_shape")
        need(tick>=i+1,"early_ack")
        need(tick<=cutoff,"late_ack")
        need(key in completions,"unowned_ack")
        need(tick>=completions[key],"early_ack")
        proof[key]=tick
    return proof


def audit(branch,groups):
    need(all(i in OPTIONAL and KINDS[i]=="data" for i in groups["allowed_drop"])
         and (branch=="A" or not groups["allowed_drop"]),"unexpected_optional")
    ids=[i for v in groups.values() for i in v]
    need(len(ids)==len(set(ids)),"overlap_state")
    need(set(groups)==set(STATES) and set(ids)==set(INDEX),"missing_terminal")
    if groups["coupled_block"] or groups["full_block"]:
        return "INCOMPLETE"
    if groups["queued"] or groups["active"] or groups["unverified"]:
        return "UNKNOWN"
    return "DEGRADED_ALLOWED" if groups["allowed_drop"] else "COMPLETE"


def prefix(proven,claim=None):
    n=next((i for i in INDEX if i not in proven),len(INDEX))
    need(claim is None or claim==n,"forged_prefix")
    return n


def p95(xs):
    return sorted(xs)[(95*len(xs)+99)//100-1] if xs else None


def simulate(plan,mode="split",caps=(1,2),durations=None,cutoff=10,missing=()):
    durations={} if durations is None else durations
    validate_plan(plan)
    options(mode,caps,durations,cutoff)
    caps=dict(zip(BRANCHES,caps))
    queue={b:[] for b in BRANCHES}
    admitted={b:[] for b in BRANCHES}
    active=dict.fromkeys(BRANCHES)
    peaks=dict.fromkeys(BRANCHES,0)
    ledger={b:{x:[] for x in STATES} for b in BRANCHES}
    finished={}
    internal={}
    evaluated={}
    stamps=[]
    for slot in range(cutoff+1):
        for b in BRANCHES:
            if active[b] is not None and active[b][1]==slot:
                i,_=active[b]
                active[b]=None
                finished[b,i]=slot
                if b=="A" and plan[i].kind=="data":
                    evaluated[i]=sum(plan[i].payload)
                if b=="W":
                    internal[i]=line(plan[i])
                if (b,i) not in missing:
                    stamps.append(receipt(plan[i],b,slot))
        if slot in INDEX:
            full={b:len(queue[b])==caps[b] for b in BRANCHES}
            if mode=="joint" and any(full.values()):
                for b in BRANCHES:
                    ledger[b]["coupled_block"].append(slot)
            else:
                for b in BRANCHES:
                    if not full[b]:
                        admitted[b].append(slot)
                        queue[b].append(slot)
                    elif b=="A" and slot in OPTIONAL:
                        ledger[b]["allowed_drop"].append(slot)
                    else:
                        ledger[b]["full_block"].append(slot)
        for b in BRANCHES:
            peaks[b]=max(peaks[b],len(queue[b]))
            need(peaks[b]<=caps[b],"bad_capacity")
            if slot<cutoff and active[b] is None and queue[b]:
                i=queue[b].pop(0)
                active[b]=(i,slot+durations.get((b,i),1))
    proof=verify_receipts(stamps,plan,finished,cutoff)
    out={}
    for b in BRANCHES:
        finals=ledger[b]
        finals.update(queued=queue[b],active=[] if active[b] is None else [active[b][0]])
        finals["proved"]=[i for i in INDEX if (b,i) in proof]
        finals["unverified"]=[i for i in INDEX if (b,i) in finished and (b,i) not in proof]
        status=audit(b,finals)
        need(sorted(admitted[b])==sorted(i for x in ("proved","unverified","queued","active") for i in finals[x]),
             "bad admission")
        out[b]=finals|{"status":status,"accepted":admitted[b],"queued_peak":peaks[b],
                       "timing":[[i,proof[b,i]] for i in finals["proved"]],
                       "age_p95":p95([proof[b,i]-i for i in finals["proved"]])}
        if b=="A":
            out[b]["metrics"]=[[i,evaluated[i]] for i in finals["proved"] if i in evaluated]
            out[b]["markers"]=[[i,plan[i].kind] for i in finals["proved"] if plan[i].kind!="data"]
        else:
            n=prefix(finals["proved"])
            out[b].update(prefix=n,beyond_prefix=[i for i in finals["proved"] if i>=n],
                          model_written=sorted(internal),
                          prefix_digest=hashlib.sha256(b"".join(internal[i] for i in range(n))).hexdigest())
    return out


def evidence():
    plan=make_plan()
    stall={("W",1):4}
    cases={"normal":simulate(plan),
           "coupled_storage_pause":simulate(plan,mode="joint",durations=stall),
           "isolated_storage_pause":simulate(plan,durations=stall),
           "analysis_pause":simulate(plan,durations={("A",1):4}),
           "analysis_local_drop":simulate(plan,durations={("A",2):3}),
           "writer_unacked":simulate(plan,missing=(("W",4),)),
           "end_pending":simulate(plan,cutoff=7)}
    ni,np,nr=0,0,0
    for ac,wc,latency in itertools.product(range(1,5),range(1,6),range(1,9)):
        a=simulate(plan,caps=(ac,wc),durations={("W",1):latency})["A"]
        need(a["timing"]==[[i,i+1] for i in INDEX],"isolation grid")
        ni+=1
    for bits in itertools.product((False,True),repeat=len(INDEX)):
        allowed=[i for i,on in enumerate(bits) if on]
        exp=max(n for n in range(len(INDEX)+1) if all(bits[:n]))
        need(prefix(allowed)==exp,"prefix grid")
        np+=1
    actual={("W",i):i+1 for i in range(4)}
    receipts=[receipt(plan[i],"W",i+1) for i in range(4)]
    for order in itertools.permutations(receipts):
        verified=verify_receipts(order,plan,actual,10)
        need(prefix([i for branch,i in verified])==4,"order grid")
        nr+=1
    return {"scope":[SCOPE,GEN],"unit":"virtual-step","plan":[dict(x._asdict()) for x in plan],
            "states":[*STATES],"cases":cases,"grids":{"isolation":ni,"prefix":np,"receipt_order":nr}}


def alter(seq,i,v):
    new=list(seq)
    new[i]=v
    return tuple(new)


def reject(name):
    plan=make_plan()
    good=receipt(plan[0],"W",1)
    completions={("W",0):1}
    changes={"wrong_plan_kind":{"kind":"end"},"wrong_scope":{"source":"other"},
             "old_generation":{"generation":3},"wrong_payload":{"payload":(1,2,3)}}
    bad_stamp={"wrong_branch":(0,"X"),"wrong_ack_scope":(2,"other"),"old_ack_generation":(3,3),
               "unknown_ack":(1,8),"wrong_digest":(5,"unrelated"),
               "wrong_endpoint":(4,"queue-accepted"),"early_ack":(6,0),
               "late_ack":(6,11),"wrong_finish_shape":(6,True)}
    try:
        if name in changes:
            plan[0]=plan[0]._replace(**changes[name])
            validate_plan(plan)
        elif name=="duplicate_plan":
            validate_plan(plan+[plan[0]])
        elif name=="missing_plan":
            validate_plan(plan[:-1])
        elif name=="bad_capacity":
            simulate(plan,caps=(0,2))
        elif name=="invalid_latency":
            simulate(plan,durations={("A",1):0})
        elif name=="wrong_cutoff":
            simulate(plan,cutoff=6)
        elif name=="wrong_rule":
            simulate(plan,mode="automatic")
        elif name in bad_stamp:
            verify_receipts([alter(good,*bad_stamp[name])],plan,completions,10)
        elif name=="duplicate_ack":
            verify_receipts([good,good],plan,completions,10)
        elif name=="unowned_ack":
            verify_receipts([receipt(plan[1],"W",3)],plan,completions,10)
        elif name=="forged_prefix":
            prefix([0,1,2,3,6,7],8)
        else:
            groups={x:[] for x in STATES}
            groups["proved"]=list(INDEX)
            if name=="unexpected_optional":
                groups["proved"].remove(3)
                groups["allowed_drop"]=[3]
            elif name=="overlap_state":
                groups["active"]=[0]
            else:
                groups["proved"].pop()
            audit("A",groups)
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
