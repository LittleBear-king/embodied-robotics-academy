"""LV090: frozen synthetic paired quality experiment; no host observations."""
import copy
import hashlib
import itertools
import json
import sys
from fractions import Fraction

PROTOCOL_BYTES = b'{"age_limit":10,"arms":["A","B"],"aux_min_each":1,"cal_holdout_error":0,"cal_raw":[20,160],"clock":"virtual-ref","coverage":"full","cpu_max":50,"decision_order":["integrity","hard-gates","gain"],"drops":{"A":[],"B":[7]},"gain_min":2,"mse_max":4,"p":95,"paired":"full-main-only","plan":[[0,"normal","F",1],[1,"normal","F",1],[2,"normal","S",1],[3,"normal","S",1],[4,"slow","F",2],[5,"slow","F",2],[6,"slow","S",2],[7,"slow","S",2]],"pool_max":2,"presentation":"receiver-presented","quantile":"nearest-rank","recovery_cutoff":8,"recovery_ids":["normal","slow"],"recovery_run":3,"source":"input-v2","unit":"virtual-step","unknown_policy":"keep-denominator","version":"lv090.challenge.v1"}'
PIN = "fc7a32a5709a5a688506a32194919c1a84ac55954649837ce3f712b44011b642"
NEGATIVES = """altered_protocol mismatched_manifest duplicate_row missing_row wrong_arm
wrong_identity wrong_stream wrong_cell wrong_clock old_cal_generation anchor_degenerate
holdout_mismatch raw_outside wrong_exposure wrong_decode wrong_select
wrong_present_endpoint chronology bad_status unauthorized_drop payload_for_unknown
bad_quality bad_cpu bad_release wrong_recovery""".split()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def freeze(raw, claimed):
    need(digest(raw)==PIN, "altered_protocol")
    need(claimed==PIN, "mismatched_manifest")
    return json.loads(raw)


def fit(train, holdout, tolerance):
    (x,y),(u,v) = train
    need(x<u and y<v and x<holdout[0]<u,"anchor_degenerate")
    s = Fraction(v-y,u-x)
    b = y - s*x
    need(abs(s*holdout[0]+b-holdout[1])<=tolerance, "holdout_mismatch")
    return s,b


def calibration(p):
    return {g:fit(((20,40+b),(160,320+b)),(80,160+b),p["cal_holdout_error"])
            for g,b in ((1,100),(2,160))}


def near_rank(xs, p):
    n = len(xs)
    return None if n==0 else sorted(xs)[(n*p+99)//100-1]


def reference(i):
    return (64+i,100+i,103+i,128+i)


def frame(arm, i, cell, stream, generation, age):
    e = 200+20*i
    point = (e+age-(100 if generation==1 else 160))//2 if age is not None else None
    return {"arm":arm,"id":i,"source":"input-v2","content":f"c{i}",
            "cell":cell,"stream":stream,"clock":"virtual-ref","cal":generation,
            "e":("exposure",e),"r":e+1,"d":("usable-decode",e+3),
            "q":("selected",e+4) if age is not None else None,
            "p":("receiver-presented",point) if age is not None else None,
            "callback":e+age+1 if age is not None else None,
            "pixels":tuple(v+(1 if i<4 else 2) for v in reference(i)) if age is not None else None,
            "state":"adopted" if age is not None else "drop","cpu":5,"release":e+28}


def arm_fixture(p, arm):
    ages = [6,8,8,10,8,10,10,12] if arm=="A" else [6,8,8,10,6,8,8,None]
    rows = [frame(arm,i,c,s,g,ages[i]) for i,c,s,g in p["plan"]]
    stories = ("BBGGGGGG","BNBGGGGG") if arm=="A" else ("BGGGGGGG","BBBGGGGG")
    episodes = [(name,arm,"virtual-ref",w) for name,w in zip(p["recovery_ids"],stories)]
    return rows, episodes, 8 if arm=="A" else 4


def align(p, arm, rows, maps):
    plans = {i:(c,s,g) for i,c,s,g in p["plan"]}
    positions = [r["id"] for r in rows]
    need(len(positions)==len(set(positions)), "duplicate_row")
    need(set(positions)==set(plans), "missing_row")
    ledger = []
    for r in sorted(rows,key=lambda x:x["id"]):
        i = r["id"]
        c,s,g = plans[i]
        need(r["arm"]==arm,"wrong_arm")
        need((r["source"],r["content"])==(p["source"],f"c{i}"),"wrong_identity")
        need(r["stream"]==s,"wrong_stream")
        need(r["cell"]==c,"wrong_cell")
        need(r["clock"]==p["clock"],"wrong_clock")
        need(r["cal"]==g,"old_cal_generation")
        e = 200+20*i
        need(r["e"]==("exposure",e),"wrong_exposure")
        d_role,d = r["d"]
        need(d_role=="usable-decode","wrong_decode")
        need(e<=r["r"]<=d,"chronology")
        need(type(r["cpu"]) is int and r["cpu"]>=0,"bad_cpu")
        state = r["state"]
        q = None
        end = None
        mse = None
        need(state in ("adopted","unknown","drop"),"bad_status")
        if state=="adopted":
            need(r["q"] is not None and r["q"][0]=="selected","wrong_select")
            need(r["p"] is not None and r["p"][0]==p["presentation"],"wrong_present_endpoint")
            q,raw = r["q"][1],r["p"][1]
            need(p["cal_raw"][0]<=raw<=p["cal_raw"][1],"raw_outside")
            slope,origin = maps[g]
            end = slope*raw+origin
            need(d<=q<=end<=r["callback"],"chronology")
            samples = r["pixels"]
            need(isinstance(samples,tuple) and len(samples)==4 and
                 all(type(x) is int and 0<=x<=255 for x in samples),"bad_quality")
            mse = Fraction(sum((x-y)**2 for x,y in zip(samples,reference(i))),4)
        else:
            need(r["p"] is None and r["pixels"] is None and r["callback"] is None,
                 "payload_for_unknown")
            if state=="drop":
                need(i in p["drops"][arm] and r["q"] is None,"unauthorized_drop")
            else:
                need(r["q"] is not None and r["q"][0]=="selected","wrong_select")
                q = r["q"][1]
                need(d<=q,"chronology")
        need(r["release"]>d and (end is None or r["release"]>=end) and
             (q is None or r["release"]>=q),"bad_release")
        ledger.append((r,None if end is None else end-e,mse,d,q,end))
    return ledger


def first_run(words, k):
    pos = words.find("G"*k)
    return None if pos<0 else pos+k


def recovery(p, arm, episodes):
    need(sorted(x[0] for x in episodes)==p["recovery_ids"],"wrong_recovery")
    out = {}
    for name,a,clock,words in episodes:
        need(a==arm and clock==p["clock"] and len(words)==p["recovery_cutoff"] and
             set(words)<=set("GBN?"),"wrong_recovery")
        out[name] = [first_run(words.replace("?","G"),p["recovery_run"]),
                     first_run(words,p["recovery_run"])]
    return out


def arm_result(p, arm, rows, episodes, setup, maps):
    ledger = align(p,arm,rows,maps)
    milestones = recovery(p,arm,episodes)
    need(type(setup) is int and setup>=0,"bad_cpu")
    cover = {}
    ages, even, by_quality = [],[],{}
    adopted, late, missing, dropped = [],[],[],[]
    for r,age,mse,_,_,_ in ledger:
        i = r["id"]
        k = r["cell"]+"/"+r["stream"]
        group = cover.setdefault(k,[0,0,0])
        group[0] += 1
        if r["state"]=="unknown":
            group[2] += 1
            missing.append(i)
        elif r["state"]=="drop":
            dropped.append(i)
        else:
            adopted.append(i)
            by_quality.setdefault(k,[]).append(mse)
            if age<=p["age_limit"]:
                group[1] += 1
                group[2] += 1
            else:
                late.append(i)
            if r["stream"]=="F":
                ages.append(age)
                if i%2==0:
                    even.append(age)
    d4,_,_,decoded,q,end = ledger[4]
    lifespans = [(d,r["release"]) for r,_,_,d,_,_ in ledger]
    pool = max(sum(a<=t<b for a,b in lifespans) for t,_ in lifespans)
    tails = {k:near_rank(v,p["p"]) for k,v in by_quality.items()}
    return {"main_p95":near_rank(ages,p["p"]),
            "even_main_p95":near_rank(even,p["p"]),"coverage":cover,
            "adopted":adopted,"late":late,"missing":missing,"dropped":dropped,
            "mse_p95":{k:str(v) for k,v in tails.items()},"cpu":setup+sum(r["cpu"] for r in rows),
            "pool":pool,"recovery":milestones,
            "frame_4_chain":[d4["e"][1],d4["r"],decoded,q,end,d4["callback"]]}


def decision(p, a, b):
    reject, uncertain = set(),set()
    for arm, entry in (("A",a),("B",b)):
        def mark(state, reason):
            state.add(reason if arm=="B" else "control:"+reason)
        for cell in p["recovery_ids"]:
            for lane in ("F","S"):
                n, count, bound = entry["coverage"][cell+"/"+lane]
                need_at = n if lane=="F" else p["aux_min_each"]
                reason = "main_floor" if lane=="F" else "aux_floor:"+cell
                if bound<need_at:
                    mark(reject,reason)
                elif count<need_at:
                    mark(uncertain,reason)
        if any(i in (2,3,6,7) for i in entry["missing"]):
            mark(uncertain,"output_evidence")
        if any(Fraction(x)>p["mse_max"] for x in entry["mse_p95"].values()):
            mark(reject,"quality")
        if entry["cpu"]>p["cpu_max"]:
            mark(reject,"cpu")
        if entry["pool"]>p["pool_max"]:
            mark(reject,"pool")
        for name,(earliest,verified) in entry["recovery"].items():
            if earliest is None:
                mark(reject,"recovery:"+name)
            elif verified is None:
                mark(uncertain,"recovery:"+name)
    all_main = all(entry["coverage"][c+"/F"][:2]==[2,2]
                   for entry in (a,b) for c in p["recovery_ids"])
    gain = a["main_p95"]-b["main_p95"] if all_main else None
    if gain is not None and gain<p["gain_min"]:
        reject.add("gain")
    return {"A":a,"B":b,"failed":sorted(reject),"unproven":sorted(uncertain),
            "gain":gain,"decision":"FAIL" if reject else "UNKNOWN" if uncertain else "PASS"}


def scenario(p,maps,kind):
    a, ep_a, setup_a = arm_fixture(p,"A")
    b, ep_b, setup_b = arm_fixture(p,"B")
    def change_age(i, age):
        row=b[i]
        b[i]=frame("B",i,row["cell"],row["stream"],row["cal"],age)
    if kind=="phase_trap":
        change_age(1,12)
        change_age(5,14)
    elif kind=="quality_guard":
        b[6]["pixels"]=tuple(v+3 for v in reference(6))
    elif kind in ("short_recovery","recovery_gap"):
        ep_b[1]=("slow","B","virtual-ref","BBBBBBGG" if kind=="short_recovery" else "BBBBBG?G")
    elif kind=="missing_receipt":
        b[5].update(state="unknown",p=None,pixels=None,callback=None)
    elif kind=="pool_rebound":
        for i in (0,1):
            b[i]["release"]=270
    elif kind=="no_gain":
        change_age(4,8)
        change_age(5,10)
    elif kind=="cost_guard":
        setup_b+=7
    elif kind=="side_floor":
        change_age(6,12)
    return decision(p,arm_result(p,"A",a,ep_a,setup_a,maps),
                    arm_result(p,"B",b,ep_b,setup_b,maps))


def grids():
    nc,nq,nr=0,0,0
    for slope,b,x in itertools.product(range(1,5),range(5),range(2,8)):
        m,c=fit(((0,b),(10,10*slope+b)),(1,slope+b),0)
        need(m*x+c==b+slope*x,"affine grid")
        nc+=1
    for seq,p in itertools.product(itertools.product(range(4),repeat=3),(1,50,95)):
        truth=next(v for v in range(4) if sum(x<=v for x in seq)*100>=p*len(seq))
        need(near_rank(seq,p)==truth,"rank grid")
        nq+=1
    for chars in itertools.product("GB?",repeat=6):
        words="".join(chars)
        best = next((k+3 for k in range(4) if "B" not in words[k:k+3]),None)
        proof = next((k+3 for k in range(4) if all(x=="G" for x in words[k:k+3])),None)
        need((first_run(words.replace("?","G"),3),first_run(words,3))==(best,proof),"recovery grid")
        nr+=1
    return {"cal":nc,"ranks":nq,"recovery":nr}


def evidence():
    p=freeze(PROTOCOL_BYTES,PIN)
    maps=calibration(p)
    kinds=("baseline","phase_trap","quality_guard","short_recovery","recovery_gap",
           "missing_receipt","pool_rebound","no_gain","cost_guard","side_floor")
    return {"protocol_sha256":PIN,"maps":{g:[int(v) for v in m] for g,m in maps.items()},
            "cases":{k:scenario(p,maps,k) for k in kinds},"grids":grids()}


def reject(name):
    p=freeze(PROTOCOL_BYTES,PIN)
    maps=calibration(p)
    rows,episodes,setup=arm_fixture(p,"B")
    edits={"wrong_arm":("arm","A"),"wrong_identity":("content","c9"),
           "wrong_stream":("stream","S"),"wrong_cell":("cell","slow"),
           "wrong_clock":("clock","receive-local"),"old_cal_generation":("cal",2),
           "raw_outside":("p",("receiver-presented",19)),
           "wrong_exposure":("e",("arrival",201)),"wrong_decode":("d",("accepted",203)),
           "wrong_select":("q",("submitted",204)),
           "wrong_present_endpoint":("p",("queued",53)),"chronology":("r",204),
           "bad_status":("state","complete"),"bad_quality":("pixels",(0,1,2,256)),
           "bad_cpu":("cpu",-1),"bad_release":("release",201),
           "payload_for_unknown":("state","unknown")}
    try:
        if name=="altered_protocol":
            v=copy.deepcopy(p)
            v["age_limit"]=14
            raw=json.dumps(v,sort_keys=True,separators=(",",":")).encode()
            freeze(raw,digest(raw))
        elif name=="mismatched_manifest":
            freeze(PROTOCOL_BYTES,"0"*64)
        elif name=="anchor_degenerate":
            fit(((20,140),(20,420)),(80,260),0)
        elif name=="holdout_mismatch":
            fit(((20,140),(160,420)),(80,261),0)
        else:
            if name=="duplicate_row":
                rows.append(rows[0])
            elif name=="missing_row":
                rows=rows[::2]
            elif name=="wrong_recovery":
                episodes[1]=("slow","A","virtual-ref","GGGGGGGG")
            elif name=="unauthorized_drop":
                rows[0]=frame("B",0,"normal","F",1,None)
            else:
                key,v=edits[name]
                rows[0][key]=v
            arm_result(p,"B",rows,episodes,setup,maps)
    except ValueError as exc:
        if str(exc)==name:
            print("REJECT "+name)
            return 231+NEGATIVES.index(name)
        raise
    raise RuntimeError("negative accepted "+name)


def exact_json(value):
    if isinstance(value,Fraction):
        return int(value) if value.denominator==1 else str(value)
    raise TypeError("unsupported evidence value")


if __name__=="__main__":
    args=sys.argv[1:]
    if args==["--evidence"]:
        print(json.dumps(evidence(),sort_keys=True,separators=(",",":"),default=exact_json))
    elif args==["--protocol"]:
        print(PROTOCOL_BYTES.decode())
    elif len(args)==2 and args[0]=="--reject" and args[1] in NEGATIVES:
        raise SystemExit(reject(args[1]))
    else:
        raise SystemExit("usage: --protocol | --evidence | --reject NAME")
