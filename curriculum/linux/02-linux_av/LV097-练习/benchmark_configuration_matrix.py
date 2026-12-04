"""LV097 virtual paired outcomes only, not hardware or process performance."""
import hashlib
import itertools
import json
import sys
from collections import Counter
from fractions import Fraction

LOADS = ("calm","burst")
FIXTURES = ("plain","detail")
ORDERS = ("ab","ba")
ARMS = ("A","B")
CELLS = tuple(itertools.product(LOADS,FIXTURES))
PLAN = tuple(itertools.product(LOADS,FIXTURES,ORDERS,ARMS))
RELEASE, CLOCK, ENDPOINT = "sf-lv097-r1","virtual-q","receiver-adopted"
LIMIT, BUDGET, QUALITY = 14,35,4
BASE_A, BASE_B = (6,8,10,12),(4,7,9,16)
CATEGORIES = ("timely","late","missing","dropped","fallback","unrun")
NEGATIVES = """duplicate_run missing_run wrong_load wrong_fixture wrong_block wrong_arm
wrong_order wrong_input wrong_seed wrong_release wrong_lock wrong_clock wrong_endpoint
invalid_exec_state payload_for_unrun bad_path duplicate_slot missing_slot bad_slot_state
early_application payload_for_missing bad_quality bad_cpu wrong_trial wrong_requested""".split()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha_label(value):
    return hashlib.sha256(value.encode()).hexdigest()


def identity(load, media, block, arm):
    seed=101+2*CELLS.index((load,media))+ORDERS.index(block)
    position=block.index(arm.lower())
    return {"load":load,"fixture":media,"block":block,"arm":arm,"position":position,
            "input":sha_label(f"fixture-v2:{load}:{media}:{seed}"),"seed":seed,
            "release":RELEASE,"lock":sha_label("closed-toolchain:"+arm),"clock":CLOCK,
            "endpoint":ENDPOINT,"trial":"/".join((load,media,block,arm)),
            "requested":"route-"+arm.lower()}


def source_slots(load):
    return (0,10,20,30,40,50) if load=="calm" else (0,1,2,30,31,32)


def create_run(load, media, block, arm, screened):
    r=identity(load,media,block,arm)
    group=CELLS.index((load,media))
    target=(BASE_A if arm=="A" else BASE_B)[group]
    if screened and (load,media,arm)==("burst","detail","B"):
        target=11
    limit=target+2*(r["position"]==0)
    ages=[limit+x for x in (-2,-1,-1,-2,-1,0)]
    q=1 if media=="plain" else 4
    frames=[(i,"observed",start+age,q) for i,(start,age) in enumerate(zip(source_slots(load),ages))]
    return r|{"execution":"run","effective":r["requested"],"slots":frames,
              "cpu":(20 if arm=="A" else 18)+3*(media=="detail")+4*(load=="burst")}


def percentile(xs,p):
    return None if not xs else sorted(xs)[(len(xs)*p+99)//100-1]


def summarize(observations):
    counts=Counter()
    age=[]
    q=[]
    for state,t,err in observations:
        if state=="observed":
            counts["late" if t>LIMIT else "timely"]+=1
            age.append(t)
            q.append(err)
        else:
            counts[state]+=1
    return dict(counts),percentile(age,95),percentile(q,95)


def inspect(r):
    load,media,block,arm=(r[k] for k in ("load","fixture","block","arm"))
    required=identity(load,media,block,arm)
    labels={"position":"wrong_order","input":"wrong_input","seed":"wrong_seed",
            "release":"wrong_release","lock":"wrong_lock","clock":"wrong_clock",
            "endpoint":"wrong_endpoint","trial":"wrong_trial","requested":"wrong_requested"}
    for name,msg in labels.items():
        need(r[name]==required[name],msg)
    need(r["execution"] in ("run","not-run"),"invalid_exec_state")
    default={"key":r["trial"],"requested":r["requested"],"effective":r["effective"],
             "position":r["position"],"input":r["input"],"seed":r["seed"],
             "lock":r["lock"],"release":r["release"],"conditional_p95":None,"quality_p95":None,
             "valid_for_pair":False,"counts":{},"cpu":r["cpu"]}
    if r["execution"]=="not-run":
        need(r["slots"]==[] and r["cpu"] is None and r["effective"] is None,"payload_for_unrun")
        return default|{"counts":{"unrun":6}}
    need(r["effective"] in ("route-a","route-b"),"bad_path")
    need(type(r["cpu"]) is int and r["cpu"]>=0,"bad_cpu")
    ids=[s[0] for s in r["slots"]]
    need(len(ids)==len(set(ids)),"duplicate_slot")
    need(set(ids)==set(range(6)),"missing_slot")
    observations=[]
    for i,st,t,mse in r["slots"]:
        need(st in ("observed","missing","dropped"),"bad_slot_state")
        if st=="observed":
            e=source_slots(load)[i]
            need(type(t) is int and t>=e,"early_application")
            need(type(mse) is int and mse>=0,"bad_quality")
            observations.append((st,t-e,mse))
        else:
            need(t is None and mse is None,"payload_for_missing")
            observations.append((st,None,None))
    counts,tail,qt=summarize(observations)
    if r["effective"]!=r["requested"]:
        return default|{"counts":{"fallback":6},"diagnostic_p95":tail}
    return default|{"counts":counts,"conditional_p95":tail,"quality_p95":qt,
                    "valid_for_pair":counts.get("timely",0)+counts.get("late",0)==6}


def stratified(rows):
    seen={}
    for r in rows:
        load,media,block,arm=k=tuple(r[p] for p in ("load","fixture","block","arm"))
        need(load in LOADS,"wrong_load")
        need(media in FIXTURES,"wrong_fixture")
        need(block in ORDERS,"wrong_block")
        need(arm in ARMS,"wrong_arm")
        need(k not in seen,"duplicate_run")
        seen[k]=inspect(r)
    need(set(seen)==set(PLAN),"missing_run")
    return seen


def paired(x,y):
    return y["conditional_p95"]-x["conditional_p95"] if x["valid_for_pair"] and y["valid_for_pair"] else None


def combine(a,b):
    return None if a is None or b is None else Fraction(a+b,2)


def report(rows):
    all_runs=stratified(rows)
    coverage={a:dict.fromkeys(CATEGORIES,0) for a in ARMS}
    failed,unknown=set(),set()
    for (*_,arm),r in all_runs.items():
        p=r["counts"]
        for k,v in p.items():
            coverage[arm][k]+=v
        for k,reason,into in (("late","late",failed),("dropped","dropped",failed),
                             ("missing","missing_endpoint",unknown),("fallback","wrong_effective_path",unknown),
                             ("unrun","not_run",unknown)):
            if p.get(k):
                into.add(reason)
        if p.get("fallback") or p.get("unrun"):
            continue
        if r["cpu"]>BUDGET:
            failed.add("cpu")
        if r["quality_p95"] is not None and r["quality_p95"]>QUALITY:
            failed.add("quality")
    diffs=[]
    effects={}
    for load,media in CELLS:
        ab,ba=(paired(all_runs[load,media,b,"A"],all_runs[load,media,b,"B"]) for b in ORDERS)
        both=combine(ab,ba)
        if both is not None and both>0:
            failed.add("tail_regression")
        effects[load+"/"+media]={"ab":ab,"ba":ba,"both":None if both is None else str(both)}
        diffs.append(both)
    full=None not in diffs
    def weighted(w):
        return str(sum(a*b for a,b in zip(w,diffs))/sum(w)) if full else None
    return {"decision":"FAIL" if failed else "UNKNOWN" if unknown else "PASS",
            "failed":sorted(failed),"unknown":sorted(unknown),"coverage":coverage,
            "runs":[all_runs[p] for p in PLAN],"effects":effects,
            "equal_stratum_delta":weighted((1,1,1,1)),
            "weighted":{"mostly_calm":weighted((4,3,2,1)),"mostly_burst_detail":weighted((1,1,2,6))},
            "interaction":str((diffs[3]-diffs[1])-(diffs[2]-diffs[0])) if full else None}


def scenario(kind):
    rows=[create_run(*p,kind!="interaction") for p in PLAN]
    target=next(r for r in rows if r["trial"]=="calm/plain/ab/B")
    hard=next(r for r in rows if r["trial"]=="burst/detail/ba/B")
    if kind=="missing_receipt":
        target["slots"][5]=(5,"missing",None,None)
    elif kind=="fallback":
        hard["effective"]="route-a"
    elif kind=="quality_guard":
        i,st,t,_=target["slots"][2]
        target["slots"][2]=(i,st,t,9)
    elif kind=="cpu_guard":
        target["cpu"]=41
    elif kind=="skipped_detail":
        for i in (4,5):
            hard["slots"][i]=(i,"dropped",None,None)
    elif kind=="not_run":
        hard.update(execution="not-run",effective=None,slots=[],cpu=None)
    return report(rows)


def grids():
    no,nr,nc=0,0,0
    for delta,d,base in itertools.product(range(-3,3),range(5),range(4,8)):
        gain=combine(paired({"valid_for_pair":True,"conditional_p95":base+d},
                            {"valid_for_pair":True,"conditional_p95":base+delta}),
                     paired({"valid_for_pair":True,"conditional_p95":base},
                            {"valid_for_pair":True,"conditional_p95":base+delta+d}))
        need(gain==delta,"block adjustment")
        no+=1
    for seq,p in itertools.product(itertools.product(range(4),repeat=3),(1,50,95)):
        rank=next(v for v in range(4) if sum(x<=v for x in seq)*100>=p*len(seq))
        need(percentile(seq,p)==rank,"rank grid")
        nr+=1
    examples=[("observed",14,2),("observed",15,2),("missing",None,None),("dropped",None,None)]
    for bits in itertools.product(range(4),repeat=3):
        counts,_,_=summarize([examples[i] for i in bits])
        need([counts.get(k,0) for k in CATEGORIES[:4]]==[bits.count(i) for i in range(4)],"denominator")
        nc+=1
    return {"order_adjustment":no,"ranks":nr,"classification":nc}


def evidence():
    names=("interaction","screened","missing_receipt","fallback","quality_guard",
           "cpu_guard","skipped_detail","not_run")
    return {"schema":"lv097.matrix.v1","contract":{"runs":16,"slots_per_run":6,"deadline":LIMIT,
            "cpu_budget":BUDGET,"mse_ceiling":QUALITY},
            "cases":{k:scenario(k) for k in names},"grids":grids()}


def reject(name):
    rows=[create_run(*p,True) for p in PLAN]
    r=rows[0]
    edits={"wrong_load":("load","rain"),"wrong_fixture":("fixture","unlisted"),
           "wrong_block":("block","bb"),"wrong_arm":("arm","C"),"wrong_order":("position",1),
           "wrong_input":("input",sha_label("different")),"wrong_seed":("seed",98),
           "wrong_release":("release","sf-lv097-r2"),"wrong_lock":("lock",sha_label("different-lock")),
           "wrong_clock":("clock","packet-arrival"),"wrong_endpoint":("endpoint","queue-entry"),
           "invalid_exec_state":("execution","done"),"payload_for_unrun":("execution","not-run"),
           "bad_path":("effective","guess"),"bad_cpu":("cpu",-1),"wrong_trial":("trial","other"),
           "wrong_requested":("requested","route-b")}
    slot_edits={"bad_slot_state":(0,"queued",4,1),"early_application":(0,"observed",-1,1),
                "payload_for_missing":(0,"missing",4,1),"bad_quality":(0,"observed",4,-1)}
    if name in edits:
        k,v=edits[name]
        r[k]=v
    elif name in slot_edits:
        r["slots"][0]=slot_edits[name]
    elif name=="duplicate_run":
        rows.append(r.copy())
    elif name=="missing_run":
        rows.pop()
    elif name=="duplicate_slot":
        r["slots"].append(r["slots"][0])
    elif name=="missing_slot":
        r["slots"].pop()
    try:
        report(rows)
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
