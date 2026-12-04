"""Recovery-distribution teaching lab: only virtual outcomes, nothing external."""
import itertools
import json
import sys
from collections import Counter
from fractions import Fraction

SCOPE, DOMAIN, ENDPOINT = "demo-feed", "virtual-q5", "receiver-adopted"
RUN, LIMIT = 3, 4
STANDARD = ("GGG", "BNGGG", "GNGGG", "GNGBNGGG",
            "BGNBG", "BNGGBG", "BNGGBGGNG", "GGBGGBGGBG")
EXTRAS = {"two_windows": "G?GBGGG", "missing_tail": "BGG?G",
          "gap_excluded": "N?BBG", "gap_irrelevant": "?BBGGG",
          "exit_ambiguous": "GG?BX", "quality_and_age": "GLGVGGG", "two_good": "GG"}
NEGATIVES = """duplicate_trial missing_trial bad_window wrong_scope old_generation wrong_domain
wrong_endpoint wrong_slot duplicate_slot missing_slot out_of_window evidence_for_gap
no_receipt_with_payload quality_without_receipt bad_metric bad_status terminal_not_last
bad_end wrong_terminal_claim quantile_empty_grid duplicate_risk_id invalid_risk_time
wrong_risk_state mixed_km_competing unknown_in_risk""".split()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def build(i, words):
    start = 100+32*i
    gen = 3+i
    policy = "exit" if words.endswith("X") else "administrative"
    rows = []
    for j, token in enumerate(words, 1):
        if token in "GBLV":
            state = "adopt"
            age, mse = {"G": (4,4), "B": (6,7), "L": (6,2), "V": (2,5)}[token]
        else:
            state = {"N":"none", "?":"gap", "X":"exit"}[token]
            age, mse = None, None
        rows.append((start+j,j,SCOPE,gen,DOMAIN,ENDPOINT,state,age,mse))
    return i,start,start+len(words),gen,policy,rows


def matches(records, expected):
    seen = [r[0] for r in records]
    need(len(seen)==len(set(seen)), "duplicate_trial")
    need(set(seen)==set(expected), "missing_trial")


def semantic(record):
    i, start, cutoff, generation, end, rows = record
    need(type(start) is int and type(cutoff) is int and start<cutoff, "bad_window")
    need(generation==3+i, "old_generation")
    need(end in ("exit","administrative"),"bad_end")
    seen, words, adopted = set(), {}, []
    exits = []
    for tick, slot, scope, gen, domain, endpoint, state, age, mse in rows:
        need(type(tick) is int and start<tick<=cutoff, "out_of_window")
        need(tick not in seen,"duplicate_slot")
        need(slot==tick-start,"wrong_slot")
        need(scope==SCOPE,"wrong_scope")
        need(gen==generation,"old_generation")
        need(domain==DOMAIN,"wrong_domain")
        need(endpoint==ENDPOINT,"wrong_endpoint")
        need(state in ("adopt","none","gap","exit"),"bad_status")
        if state=="adopt":
            need(age is not None, "no_receipt_with_payload")
            need(type(age) is int and age>=0 and type(mse) is int and mse>=0,"bad_metric")
            word = "G" if age<=LIMIT and mse<=LIMIT else "B"
            adopted.append(slot)
        else:
            if state=="gap":
                need(age is None and mse is None, "evidence_for_gap")
            else:
                need(mse is None,"quality_without_receipt")
                need(age is None,"no_receipt_with_payload")
            word = {"none":"B","gap":"?","exit":"X"}[state]
            if state=="exit":
                exits.append(tick)
        words[slot] = word
        seen.add(tick)
    need(seen==set(range(start+1,cutoff+1)),"missing_slot")
    need(not exits or exits==[cutoff],"terminal_not_last")
    need((end=="exit")==bool(exits),"wrong_terminal_claim")
    return "".join(words[k] for k in range(1,cutoff-start+1)), adopted


def first_triplet(words):
    k = words.find("G"*RUN)
    return None if k<0 else k+RUN


def classify(words):
    exit_now = words.endswith("X")
    verified = first_triplet(words)
    earliest = first_triplet(words.replace("?", "G"))
    future = None
    if verified is not None:
        state = "confirmed" if earliest==verified else "interval"
    elif earliest is not None:
        state = "unknown_before_exit" if exit_now else "unknown"
    elif exit_now:
        state = "competing"
    else:
        state = "right"
        could = words.replace("?", "G")
        suffix = len(could)-len(could.rstrip("G"))
        future = len(words)+RUN-suffix
    return state,earliest,verified,future


def assess(rec):
    i,start,cutoff,_,_,_ = rec
    words, adoption = semantic(rec)
    state,lo,hi,future = classify(words)
    return {"id":i,"state":state,"last":cutoff-start,"lo":lo,"hi":hi,
            "earliest_future":future,"first_adopted":min(adoption,default=None),
            "first_good":words.index("G")+1 if "G" in words else None,
            "verified_run_start":hi-RUN+1 if hi is not None else None}


def deadline(trials, d):
    definite = sum(r["hi"] is not None and r["hi"]<=d for r in trials)
    possible = sum(any(v is not None and v<=d for v in (r["lo"], r["earliest_future"]))
                   for r in trials)
    return [definite,possible]


def risk_table(events, allow_competing):
    need(events and len({e[0] for e in events})==len(events),"duplicate_risk_id")
    for _,time,state in events:
        need(type(time) is int and time>0,"invalid_risk_time")
        need(state not in ("interval","unknown","unknown_before_exit"), "unknown_in_risk")
        need(state in ("confirmed","right","competing"),"wrong_risk_state")
        need(allow_competing or state!="competing","mixed_km_competing")
    n, surv, recv, quit_ = len(events), Fraction(1), Fraction(0), Fraction(0)
    output = []
    for t in sorted({e[1] for e in events}):
        count = Counter(s for _,v,s in events if v==t)
        d,c,x = [count[s] for s in ("confirmed","right","competing")]
        recv += surv * Fraction(d,n)
        quit_ += surv * Fraction(x,n)
        surv *= Fraction(n-d-x,n)
        need(surv+recv+quit_==1, "conservation")
        output.append([t,n,d,c,x,str(surv),str(recv),str(quit_)])
        n -= d+c+x
    return output


def invert(risk, percent):
    need(bool(risk),"quantile_empty_grid")
    return next((r[0] for r in risk if Fraction(r[6])*100>=percent),None)


def percentile(seq,p):
    return sorted(seq)[(len(seq)*p+99)//100-1] if seq else None


def cohort(words, competing):
    records = [build(i,w) for i,w in enumerate(words)]
    matches(records,range(8))
    trials = [assess(r) for r in records]
    events = [(r["id"],r["lo"] if r["state"]=="confirmed" else r["last"],r["state"]) for r in trials]
    risk = risk_table(events, competing)
    times = [r["lo"] for r in trials if r["state"]=="confirmed"]
    out = {"trials":trials,"states":dict(Counter(r["state"] for r in trials)),
           "completed_p":[percentile(times,p) for p in (50,95)],
           "recover_quantiles":[invert(risk,p) for p in (50,95)],
           "deadlines":{str(k):deadline(trials,k) for k in (5,8,10)},
           "risk":risk}
    if competing:
        wrong = risk_table([(i,t,"right" if s=="competing" else s) for i,t,s in events], False)
        out["wrong_km_recovery_at_8"] = next(r[6] for r in wrong if r[0]==8)
    return out


def reference_first_exact(words):
    return next((i+1 for i in range(2,len(words)) if set(words[i-2:i+1])=={"G"}),None)


def check_grids():
    ng,nq,nr = 0,0,0
    for length in range(1,7):
        for chars in itertools.product("BG?",repeat=length):
            words = "".join(chars)
            gaps = [i for i,x in enumerate(words) if x=="?"]
            possible = []
            for guesses in itertools.product("BG",repeat=len(gaps)):
                known = list(chars)
                for i,g in zip(gaps,guesses):
                    known[i] = g
                possible.append(reference_first_exact(known))
            finite = [v for v in possible if v is not None]
            state,lo,hi,future = classify(words)
            expected_state = ("right" if not finite else
                              "unknown" if None in possible else
                              "confirmed" if min(finite)==max(finite) else "interval")
            need((state,lo,hi)==(expected_state,min(finite,default=None),
                                 None if None in possible else max(finite)), "gap grid")
            if expected_state=="right":
                optimistic = list(words.replace("?","G")+"GGG")
                need(future==reference_first_exact(optimistic),"future earliest")
            ng += 1
    for seq,p in itertools.product(itertools.product(range(4),repeat=3),(1,50,95)):
        truth = next(k for k in range(4) if sum(v<=k for v in seq)*100>=p*len(seq))
        need(percentile(seq,p)==truth,"rank")
        nq += 1
    options = ((1,"confirmed"),(2,"confirmed"),(1,"right"),(2,"right"),(1,"competing"))
    for records in itertools.product(options,repeat=4):
        table = risk_table([(i,t,s) for i,(t,s) in enumerate(records)],True)
        # Reference assigns equal current mass to each surviving identity, removes absorption,
        # and redistributes mass after administrative loss only.
        masses = {i:Fraction(1,4) for i in range(4)}
        absorbed = {"confirmed":Fraction(0),"competing":Fraction(0)}
        for t,_,_,_,_,ss,rr,xx in table:
            exposed = [i for i,(v,s) in enumerate(records) if v==t and s!="right"]
            for i in exposed:
                absorbed[records[i][1]] += masses.pop(i)
            hold = sum(masses.values())
            for i,(v,s) in enumerate(records):
                if v==t and s=="right":
                    del masses[i]
            for i in masses:
                masses[i] = hold/len(masses)
            need([ss,rr,xx]==list(map(str,[hold,absorbed["confirmed"],absorbed["competing"]])),"risk grid")
        nr += 1
    return {"gaps":ng,"ranks":nq,"risk":nr}


def evidence():
    competing = list(STANDARD)
    competing[4] = competing[4][:-1]+"X"
    competing[5] = competing[5][:-1]+"X"
    return {"schema":"lv089.recovery.v1","unit":"virtual-step",
            "contract":{"run":RUN,"age_ceiling":LIMIT,"mse_ceiling":LIMIT,"domain":DOMAIN},
            "standard":cohort(STANDARD,False),"competing":cohort(competing,True),
            "extras":{n:assess(build(i,w)) for i,(n,w) in enumerate(EXTRAS.items())},
            "grids":check_grids()}


def change(seq,i,v):
    result=list(seq)
    result[i]=v
    return tuple(result)


def reject(name):
    rec = build(0,"GGG")
    rows = rec[-1]
    mutations = {"wrong_scope":(2,"other"),"old_generation":(3,2),"wrong_domain":(4,"other"),
                 "wrong_endpoint":(5,"decoder-output"),"wrong_slot":(1,2),
                 "out_of_window":(0,104),"evidence_for_gap":(6,"gap"),
                 "quality_without_receipt":(6,"none"),"bad_metric":(7,-1),"bad_status":(6,"heartbeat")}
    risk_mutations = {"invalid_risk_time":(2,"confirmed",0), "wrong_risk_state":(2,"lost",1),
                      "unknown_in_risk":(2,"unknown",1), "mixed_km_competing":(2,"competing",1),
                      "duplicate_risk_id":(0,"right",1)}
    try:
        if name=="duplicate_trial":
            matches([rec,rec],[0])
        elif name=="missing_trial":
            matches([rec],[0,1])
        elif name=="bad_window":
            assess(change(rec,2,100))
        elif name in mutations:
            rows[0]=change(rows[0],*mutations[name])
            assess(rec)
        elif name=="duplicate_slot":
            rows.append(rows[0])
            assess(rec)
        elif name=="missing_slot":
            rows.pop(0)
            assess(rec)
        elif name=="no_receipt_with_payload":
            r = list(rows[0])
            r[6],r[8] = "none",None
            rows[0] = tuple(r)
            assess(rec)
        elif name=="terminal_not_last":
            assess(build(0,"XGG"))
        elif name=="bad_end":
            assess(change(rec,4,"stop"))
        elif name=="wrong_terminal_claim":
            assess(change(rec,4,"exit"))
        elif name=="quantile_empty_grid":
            invert([],95)
        else:
            i,s,t = risk_mutations[name]
            risk_table([(0,1,"confirmed"),(i,t,s)],False)
    except ValueError as exc:
        if str(exc)==name:
            print("REJECT "+name)
            return 231+NEGATIVES.index(name)
        raise
    raise RuntimeError("negative accepted "+name)


if __name__ == "__main__":
    if sys.argv[1:]==["--evidence"]:
        print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
    elif len(sys.argv)==3 and sys.argv[1]=="--reject" and sys.argv[2] in NEGATIVES:
        raise SystemExit(reject(sys.argv[2]))
    else:
        raise SystemExit("usage: --evidence | --reject NAME")
