"""Finite paper-trace sampling. No OS clocks, sensors, media or entropy."""
import argparse
import json
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


NAMES = """
duplicate-slot unknown-slot wrong-epoch wrong-endpoint wrong-clock missing-plan
phase-outside bad-stride silent-skip empty-completed-quantile known-failure-not-zero
missing-not-fast uniform-claims-independence fixed-sample-not-population
phase-projection-not-identifying trigger-no-denominator trigger-duplicate trigger-scope
trigger-missing-watermark trigger-not-population-quantile equal-limit-not-late
support-not-covered wrong-window-unit weights-require-probs window-peak-not-snapshot
""".split()
REASONS={name:231+i for i,name in enumerate(NAMES)}
SCOPE=("cell-s","stream-q",7)
CLOCK=("virtual-s",4)
N=24
WIDTH=4
LIMIT=10
PERIODIC=tuple(range(3,N,4))
CLUSTER=tuple(range(9,15))
ENDPOINTS=("decode-usable","presentation-event")


class Refused(Exception):
    pass


def need(ok,reason):
    if not ok:
        raise Refused(reason)


@dataclass(frozen=True)
class Event:
    ident: int
    decode: int
    present: int | None
    status: str="presented"
    scope: tuple=SCOPE
    clock: tuple=CLOCK
    endpoints: tuple=ENDPOINTS


def make(large,missing=False):
    rows=[]
    # Reverse log delivery is intentional; opportunity identity is canonical.
    for i in reversed(range(N)):
        d=100*i
        drop=missing and i==8
        gap=missing and i==12
        status="blocked" if drop else ("unknown" if gap else "presented")
        rows.append(Event(i,d,d+(17 if i in large else 4) if status=="presented" else None,status))
    return rows


def age(r):
    if r.status=="blocked":
        need(r.present is None,"known-failure-not-zero")
        return None
    if r.status=="unknown":
        need(r.present is None,"missing-not-fast")
        return None
    need(r.status=="presented" and r.present is not None and r.present>=r.decode,"wrong-endpoint")
    return r.present-r.decode


def index(rows,n=N):
    found={}
    for r in rows:
        need(0<=r.ident<n,"unknown-slot")
        need(r.ident not in found,"duplicate-slot")
        need(r.scope==SCOPE,"wrong-epoch")
        need(r.endpoints==ENDPOINTS,"wrong-endpoint")
        need(r.clock==CLOCK,"wrong-clock")
        age(r)
        found[r.ident]=r
    need(set(found)==set(range(n)),"missing-plan")
    return found


def fixed_ids(n,stride,p):
    need(stride>0,"bad-stride")
    need(0<=p<stride,"phase-outside")
    return [i for i in range(n) if i%stride==p]


def rank(values,p):
    need(bool(values),"empty-completed-quantile")
    k=(len(values)*p+99)//100
    return sorted(values)[k-1]


def summary(book,ids):
    rs=[book[i] for i in ids]
    a=[v for q in rs if (v:=age(q)) is not None]
    return {"planned":len(rs),"presented":len(a),"on_time":sum(x<=LIMIT for x in a),
            "late":sum(x>LIMIT for x in a),"blocked":sum(r.status=="blocked" for r in rs),
            "unknown":sum(r.status=="unknown" for r in rs),"p50":rank(a,50),"p95":rank(a,95)}


def capture_policy(book,plan,actual):
    need(actual==plan,"silent-skip")
    s=summary(book,actual)
    return {"ids":actual,"chosen":s["planned"],"presented":s["presented"],"late":s["late"],
            "p95":s["p95"],"blocked":s["blocked"],"unknown":s["unknown"],"scope":"selected-only"}


def require_census(ids):
    need(len(ids)==N and set(ids)==set(range(N)),"fixed-sample-not-population")


def validate_prob(probabilities,identities):
    need(probabilities is not None and all(i in probabilities and 0<probabilities[i]<=1 for i in identities),
         "weights-require-probs")


def independent_design(name):
    need(name=="independent-per-block","uniform-claims-independence")


def moments(hist,n):
    count=sum(hist)
    mean=sum(F(k,n)*v for k,v in enumerate(hist))/count
    var=sum((F(k,n)-mean)**2*v for k,v in enumerate(hist))/count
    return str(mean),str(var),str(F(hist[0],count))


def design(book):
    per_block=[tuple(age(book[j])>LIMIT for j in range(k,k+WIDTH)) for k in range(0,N,WIDTH)]
    single=[0]*7
    for p in range(WIDTH):
        single[sum(block[p] for block in per_block)]+=1
    independent_design("independent-per-block")
    validate_prob({i:F(1,4) for i in range(N)},range(N))
    hist=[0]*7
    joint=0
    for choices in product(range(WIDTH),repeat=len(per_block)):
        hist[sum(per_block[i][p] for i,p in enumerate(choices))]+=1
        joint+=int(per_block[0][choices[0]] and per_block[1][choices[1]])
    gmean,gvar,gmiss=moments(single,6)
    smean,svar,smiss=moments(hist,6)
    return {"global_phase_outcomes":sum(single),"global_phase_miss":gmiss,"global_phase_mean":gmean,
            "global_phase_variance":gvar,"stratified_outcomes":sum(hist),"stratified_histogram":hist,
            "stratified_miss":smiss,"stratified_mean":smean,"stratified_variance":svar,
            "per_slot_inclusion":str(F(1,WIDTH)),
            "two_specific_lates_global":str(F(sum(per_block[0][j] and per_block[1][j] for j in range(WIDTH)),WIDTH)),
            "two_specific_lates_stratified":str(F(joint,sum(hist)))}


@dataclass(frozen=True)
class Trigger:
    ids: tuple
    count: int | None=N
    scope: tuple=SCOPE
    closed: bool=True


def validate_trigger(ledger,book,population_quantile=False):
    need(ledger.count is not None,"trigger-no-denominator")
    need(len(set(ledger.ids))==len(ledger.ids),"trigger-duplicate")
    need(ledger.scope==SCOPE,"trigger-scope")
    need(ledger.closed,"trigger-missing-watermark")
    need(ledger.count==N and len(book)==N and all(age(book[i]) is not None for i in book),
         "support-not-covered")
    need(all(i in book and age(book[i])>LIMIT for i in ledger.ids),"equal-limit-not-late")
    # Only this teaching fixture has an independent full ledger available for checking.
    need(set(ledger.ids)=={i for i in book if age(book[i])>LIMIT},"support-not-covered")
    need(not population_quantile,"trigger-not-population-quantile")
    tail=sorted(age(book[i]) for i in ledger.ids)
    offset=ledger.count-len(tail)

    def certified_tail(p):
        k=(p*ledger.count+99)//100
        return tail[k-offset-1] if k>offset else None

    return {"denominator":ledger.count,"late_ids":list(ledger.ids),
            "late_fraction":str(F(len(ledger.ids),ledger.count)),
            "conditional_p95":rank(tail,95) if tail else None,
            "population_p95_from_trigger":None,
            "certified_tail_p95":certified_tail(95),"certified_tail_p50":certified_tail(50)}


def high_water(book,support,unit,style="event-maximum"):
    need(unit=="opportunity-index","wrong-window-unit")
    need(style=="event-maximum","window-peak-not-snapshot")
    need(set(support)==set(range(N)) and all(age(book[i]) is not None for i in support),
         "support-not-covered")
    return [max(age(book[j]) for j in range(i,i+WIDTH)) for i in range(0,N,WIDTH)]


def indistinguishable(a,b):
    chosen=fixed_ids(N,WIDTH,0)
    left=[a[i] for i in chosen]
    right=[b[i] for i in chosen]
    s,t=summary(a,range(N)),summary(b,range(N))
    lo=sum(age(a[i])>LIMIT for i in chosen)
    hi=lo+N-len(chosen)
    return {"phase":0,"same_projection":left==right,"full_late":[s["late"],t["late"]],
            "full_p95":[s["p95"],t["p95"]],"late_share_bounds":[str(F(lo,N)),str(F(hi,N))]}


def grids(num_strata):
    p=r=0
    for mask,phase in product(product((0,1),repeat=8),range(WIDTH)):
        ids=fixed_ids(8,WIDTH,phase)
        need([mask[i] for i in ids]==list(mask[phase::WIDTH]),"phase sweep")
        p+=1
    for values,q in product(product(range(4),repeat=4),(50,80,95)):
        cdf=next(t for t in range(4) if 100*sum(x<=t for x in values)>=q*4)
        need(rank(values,q)==cdf,"rank sweep")
        r+=1
    return {"phase_partition":p,"stratified":num_strata,"rank":r}


def evidence():
    before=index(make(PERIODIC))
    cluster=index(make(CLUSTER))
    gaps=index(make(PERIODIC,True))
    full=summary(before,range(N))
    fixed=[capture_policy(before,i,i) for p in range(WIDTH) if (i:=fixed_ids(N,WIDTH,p))]
    c=[summary(cluster,fixed_ids(N,WIDTH,p)) for p in range(WIDTH)]
    rotate=[WIDTH*i+(i%WIDTH) for i in range(N//WIDTH)]
    rr=summary(before,rotate)
    d=design(before)
    zero=fixed_ids(N,WIDTH,0)
    whole_cluster=summary(cluster,range(N))
    return {
        "population":full,
        "fixed":fixed,
        "clustered":{"late_in_each_phase":[t["late"] for t in c],"p95":[t["p95"] for t in c],
                     "full_late":whole_cluster["late"],"full_p95":whole_cluster["p95"]},
        "rotation":{"ids":rotate,"late":rr["late"],"p95":rr["p95"],"scope":"selected-only"},
        "design":d,
        "indistinguishable":indistinguishable(index(make(())),before),
        "missing":{"whole":summary(gaps,range(N)),"phase0":capture_policy(gaps,zero,zero)},
        "trigger":validate_trigger(Trigger(PERIODIC),before),
        "windows":{"fixed_samples":[age(before[i]) for i in zero],
                   "full_high_water":high_water(before,range(N),"opportunity-index"),
                   "certification":"all-24-discrete-opportunities"},
        "grids":grids(d["stratified_outcomes"]),
    }


def counterexample(name):
    xs=make(PERIODIC)
    book=index(xs)
    p0=fixed_ids(N,WIDTH,0)
    if name in ("duplicate-slot","unknown-slot","wrong-epoch","wrong-endpoint","wrong-clock","missing-plan"):
        if name=="duplicate-slot":
            index(xs+[xs[0]])
        elif name=="missing-plan":
            index(xs[1:])
        else:
            bad={"unknown-slot":{"ident":24},"wrong-epoch":{"scope":(*SCOPE[:-1],8)},
                 "wrong-endpoint":{"endpoints":(ENDPOINTS[0],"submission")},
                 "wrong-clock":{"clock":("different",4)}}[name]
            index([replace(xs[0],**bad),*xs[1:]])
    elif name=="phase-outside":
        fixed_ids(N,WIDTH,WIDTH)
    elif name=="bad-stride":
        fixed_ids(N,0,0)
    elif name=="silent-skip":
        capture_policy(book,p0,p0[:-1])
    elif name=="empty-completed-quantile":
        rank([],95)
    elif name in ("known-failure-not-zero","missing-not-fast"):
        target="blocked" if name=="known-failure-not-zero" else "unknown"
        age(replace(book[0],status=target,present=book[0].decode))
    elif name=="uniform-claims-independence":
        independent_design("one-common-phase")
    elif name=="fixed-sample-not-population":
        require_census(p0)
    elif name=="phase-projection-not-identifying":
        w=indistinguishable(index(make(())),book)
        need(not w["same_projection"] or w["full_p95"][0]==w["full_p95"][1],name)
    elif name=="weights-require-probs":
        validate_prob(None,p0)
    elif name in ("support-not-covered","wrong-window-unit","window-peak-not-snapshot"):
        high_water(book,range(N-1) if name=="support-not-covered" else range(N),
                   "elapsed-seconds" if name=="wrong-window-unit" else "opportunity-index",
                   "instantaneous-snapshot" if name=="window-peak-not-snapshot" else "event-maximum")
    else:
        ticket=Trigger(PERIODIC)
        if name=="equal-limit-not-late":
            validate_trigger(replace(ticket,ids=(0,*PERIODIC)),
                             {**book,0:replace(book[0],present=book[0].decode+LIMIT)})
        elif name=="trigger-not-population-quantile":
            validate_trigger(ticket,book,population_quantile=True)
        else:
            what={"trigger-no-denominator":{"count":None},"trigger-duplicate":{"ids":PERIODIC+PERIODIC[:1]},
                  "trigger-scope":{"scope":(*SCOPE[:-1],6)},"trigger-missing-watermark":{"closed":False}}[name]
            validate_trigger(replace(ticket,**what),book)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence",action="store_true")
    mode.add_argument("--reject",choices=NAMES)
    args=parser.parse_args()
    try:
        if args.evidence:
            print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
            return 0
        counterexample(args.reject)
    except Refused as exc:
        if str(exc)==args.reject:
            print("REJECT",str(exc))
            return REASONS[str(exc)]
        print("UNVERIFIED",str(exc))
        return 70
    print("UNEXPECTED_ACCEPT",args.reject)
    return 70


if __name__=="__main__":
    raise SystemExit(main())
