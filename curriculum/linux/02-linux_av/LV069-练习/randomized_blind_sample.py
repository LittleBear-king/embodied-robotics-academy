"""Synthetic blind-review workflow. No human, media payload, device, or time source."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product
import json
import sys


class Invalid(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Invalid(reason)


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode("ascii")).hexdigest()


SEED = "LV069-frozen-17"
STRATA = {"startup":tuple(f"S{i}" for i in range(4)),
          "steady":tuple(f"M{i}" for i in range(6)),
          "tail":tuple(f"T{i}" for i in range(2))}
QUOTA = 2
JUDGES = ("L1","L2")
CHOICES = ("one","two","tie","unjudgable")
SYNTHETIC_CHOICES = {
    "S2":("candidate","candidate"),"S3":("reference","tie"),
    "M5":("candidate","reference"),"M3":("candidate","tie"),
    "T0":("candidate","unjudgable"),"T1":("reference",None),
}
VISUAL = {"S2":(20,22),"S3":(38,40),"M5":(40,42),
          "M3":None,"T0":(54,58),"T1":(42,44)}


def token(*parts,seed=SEED):
    return sha256("|".join((seed,*parts)).encode("ascii")).hexdigest()


def design(seed=SEED, frame=STRATA):
    return {"schema":"lv069-d1","seed":seed,"frame":frame,"quota":QUOTA,
            "pair":["reference","candidate"],"judges":JUDGES,"generation":7}


def verify_design(proposed,frozen):
    members = [item for rows in proposed["frame"].values() for item in rows]
    need(len(set(members)) == len(members),"population_identity_mismatch")
    need(digest(proposed) == frozen,"design_commitment_mismatch")


def draw(contract):
    return {g:sorted(rows,key=lambda x:(token("sample",g,x,seed=contract["seed"]),x))[:QUOTA]
            for g,rows in contract["frame"].items()}


def schedule(sample,lock=False):
    private = []
    for i,j in enumerate(JUDGES):
        units = [x for row in sample.values() for x in row]
        ordered = sorted(units,key=lambda x:(token("sequence",j,x),x))
        for seq,u in enumerate(ordered,1):
            if lock:
                first = True
            else:
                initially_first = int(token("side",u)[-1],16) % 2 == 0
                first = initially_first if i == 0 else not initially_first
            private.append({"judge":j,"sequence":seq,"trial":token("trial",j,u)[:16],
                            "unit":u,"candidate_position":1 if first else 2})
    return private


def orientation(rows):
    ids = {r["trial"] for r in rows}
    need(len(ids)==len(rows),"duplicate_trial_token")
    by_unit = {}
    for r in rows:
        by_unit.setdefault(r["unit"], []).append(r["candidate_position"])
    need(all(sorted(n)==[1,2] for n in by_unit.values()),"order_balance_mismatch")


def projection(rows):
    return [{"judge":r["judge"],"sequence":r["sequence"],"trial":r["trial"],"slots":[1,2]}
            for r in rows]


def ratings(rows):
    out = []
    for r in rows:
        side = SYNTHETIC_CHOICES[r["unit"]][JUDGES.index(r["judge"])]
        if side is None:
            continue
        if side in ("reference","candidate"):
            position = r["candidate_position"] if side == "candidate" else 3-r["candidate_position"]
            side = CHOICES[position-1]
        out.append({"judge":r["judge"],"trial":r["trial"],"choice":side})
    return out


def verify_ballots(rows,votes):
    known = {(r["judge"],r["trial"]) for r in rows}
    by_key = {}
    for v in votes:
        k = v["judge"],v["trial"]
        need(k in known,"unknown_ballot")
        need(k not in by_key,"duplicate_ballot")
        need(v["choice"] in CHOICES,"invalid_ballot_value")
        by_key[k] = v["choice"]
    return by_key


def ballot_hash(votes):
    return digest(sorted(votes,key=lambda b:(b["judge"],b["trial"])))


def reveal(rows,votes,sealed):
    need(sealed is not None,"rating_not_sealed")
    by_key = verify_ballots(rows,votes)
    need(ballot_hash(votes)==sealed,"rating_commitment_mismatch")
    result = []
    for r in rows:
        val = by_key.get((r["judge"],r["trial"]),"missing")
        if val in CHOICES[:2]:
            val = "candidate" if CHOICES.index(val)+1 == r["candidate_position"] else "reference"
        result.append({"unit":r["unit"],"judge":r["judge"],"vote":val})
    return result


def anchor(u):
    return {"unit":u,"generation":7,"binding":"A-minus-V-candidate",
            "audio_ms":(40,42),"visual_ms":VISUAL[u]}


def sync_row(u,r):
    need(r["unit"] == u and r["generation"] == 7 and r["binding"] == "A-minus-V-candidate",
         "anchor_identity_mismatch")
    a,v = r["audio_ms"],r["visual_ms"]
    if a is None or v is None:
        return {"id":u,"generation":7,"audio_ms":a,"visual_ms":v,"error_ms":None,"state":"unknown"}
    need(a[0]<=a[1] and v[0]<=v[1],"invalid_anchor_range")
    lo,hi = a[0]-v[1],a[1]-v[0]
    if -10 <= lo <= hi <= 10:
        state = "pass"
    elif lo > 10 or hi < -10:
        state = "fail"
    else:
        state = "mixed"
    return {"id":u,"generation":7,"audio_ms":a,"visual_ms":v,"error_ms":[lo,hi],"state":state}


def enumerate_design():
    combos = list(product(*(combinations(v,QUOTA) for v in STRATA.values())))
    hits = Counter(x for pack in combos for row in pack for x in row)
    incl = {}
    probs = {}
    for g,units in STRATA.items():
        incl[g] = hits[units[0]]
        probs[g] = str(Fraction(QUOTA,len(units)))
        for u in units:
            need(Fraction(hits[u],len(combos))==Fraction(QUOTA,len(units)),"design_oracle")
    return {"combinations":len(combos),"inclusions":incl,"sampling_fractions":probs}


def stringify_pair(a,b):
    return [str(a),str(b)]


def bounds(sample,seen):
    sizes = {g:len(v) for g,v in STRATA.items()}
    n = sum(sizes.values())
    recorded = {r["id"]:r["state"] for r in seen}
    fails = {"fail"}
    possible = {"fail","mixed","unknown"}
    sf = sum(x in fails for x in recorded.values())
    sp = sum(x in possible for x in recorded.values())
    m = len(recorded)
    weighted = [sum(Fraction(sizes[g],n)*Fraction(sum(recorded[x] in allowed for x in picks),len(picks))
                   for g,picks in sample.items()) for allowed in (fails,possible)]
    return {"unweighted_sample":stringify_pair(Fraction(sf,m),Fraction(sp,m)),
            "design_weighted_sample":[str(x) for x in weighted],
            "finite_population_identified":stringify_pair(Fraction(sf,n),Fraction(sp+n-m,n))}


def fixture():
    pre = design()
    frozen = digest(pre)
    verify_design(pre,frozen)
    sample = draw(pre)
    private = schedule(sample)
    orientation(private)
    return frozen,sample,private


def evidence():
    frozen,sample,rows = fixture()
    pub = projection(rows)
    votes = ratings(rows)
    sealed = ballot_hash(votes)
    revealed = reveal(rows,votes,sealed)
    tally = Counter(r["vote"] for r in revealed)
    c,r,t = (tally[x] for x in ("candidate","reference","tie"))
    n = len(rows)
    s = [sync_row(u,anchor(u)) for part in sample.values() for u in part]
    return {
        "design_sha256":frozen,"sample":sample,"design":enumerate_design(),"public":pub,
        "public_sha256":digest(pub),"sealed_ratings_sha256":sealed,"tally":dict(tally),
        "sealed_ballots":votes,"revealed_key":rows,
        "votes":{"planned":n,"received":len(votes),"directional":c+r,
                 "directional_candidate":str(Fraction(c,c+r)),
                 "among_scorable_candidate":str(Fraction(c,c+r+t)),
                 "candidate_planned_bounds":stringify_pair(Fraction(c,n),
                     Fraction(c+tally["unjudgable"]+tally["missing"],n))},
        "order":{"balanced_candidate_first":sum(x["candidate_position"]==1 for x in rows),
                 "balanced_reference_first":sum(x["candidate_position"]==2 for x in rows),
                 "always_first_balanced_candidate":sum(x["candidate_position"]==1 for x in rows),
                 "always_first_locked_candidate":sum(x["candidate_position"]==1 for x in schedule(sample,True))},
        "sync":s,"failure_bounds":bounds(sample,s),
        "primary_clusters":sum(map(len,sample.values())),"public_trials":n,
        "contrasts":{a["id"]:{"candidate_votes":sum(v["unit"]==a["id"] and v["vote"]=="candidate" for v in revealed),
                    "sync":a["state"]} for a in s if a["state"]=="fail"},
    }


REJECTIONS = {
    "changed-seed":(241,"design_commitment_mismatch"),"picked-easy":(242,"sample_commitment_mismatch"),
    "duplicate-source":(243,"population_identity_mismatch"),"all-first":(244,"order_balance_mismatch"),
    "label-leak":(245,"public_projection_mismatch"),"early-reveal":(246,"rating_not_sealed"),
    "changed-after-seal":(247,"rating_commitment_mismatch"),"duplicate-score":(248,"duplicate_ballot"),
    "wrong-token":(249,"unknown_ballot"),"drop-missing":(250,"planned_denominator_mismatch"),
    "wrong-generation":(251,"anchor_identity_mismatch"),"same-time-other-sample":(252,"anchor_identity_mismatch"),
    "missing-as-zero":(253,"sync_state_mismatch"),"blind-is-sync":(254,"independent_gate_mismatch"),
}


def reject(name):
    frozen,sample,rows = fixture()
    votes = ratings(rows)
    sealed = ballot_hash(votes)
    if name == "changed-seed":
        verify_design(design("read-results-then-seed"),frozen)
    elif name == "picked-easy":
        need(sample == {**sample,"startup":["S0","S3"]},"sample_commitment_mismatch")
    elif name == "duplicate-source":
        verify_design(design(frame={**STRATA,"steady":("S2",*STRATA["steady"][1:])}),frozen)
    elif name == "all-first":
        orientation(schedule(sample,True))
    elif name == "label-leak":
        p=projection(rows)
        leaked=[dict(p[0],candidate_position=rows[0]["candidate_position"]),*p[1:]]
        need(leaked==p,"public_projection_mismatch")
    elif name == "early-reveal":
        reveal(rows,votes,None)
    elif name == "changed-after-seal":
        changed = "two" if votes[0]["choice"]=="one" else "one"
        reveal(rows,[dict(votes[0],choice=changed),*votes[1:]],sealed)
    elif name == "duplicate-score":
        verify_ballots(rows,[*votes,votes[0]])
    elif name == "wrong-token":
        verify_ballots(rows,[dict(votes[0],trial="not-a-planned-trial"),*votes[1:]])
    elif name == "drop-missing":
        need(len(votes)==len(rows),"planned_denominator_mismatch")
    elif name == "wrong-generation":
        sync_row("S2",dict(anchor("S2"),generation=8))
    elif name == "same-time-other-sample":
        sync_row("S2",dict(anchor("S2"),unit="S3"))
    elif name == "missing-as-zero":
        need(sync_row("M3",anchor("M3"))["error_ms"]==[0,0],"sync_state_mismatch")
    else:
        revealed = reveal(rows,votes,sealed)
        favored = all(v["vote"]=="candidate" for v in revealed if v["unit"]=="S2")
        need(not favored or sync_row("S2",anchor("S2"))["state"]=="pass","independent_gate_mismatch")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence",action="store_true")
    g.add_argument("--public",action="store_true")
    g.add_argument("--reject",choices=REJECTIONS)
    args=p.parse_args()
    try:
        if args.evidence or args.public:
            print(json.dumps(evidence() if args.evidence else projection(fixture()[2]),
                             sort_keys=True,separators=(",",":")))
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
