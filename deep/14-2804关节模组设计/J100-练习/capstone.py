"""J100 capstone: cross-evidence toy calculations, never a product or release."""
import json
import math
from pathlib import Path

DOMAINS={"mechanical","electrical","firmware","simulation","bench","production"}


def float_fields(s,keys):
    v=tuple(s[k] for k in keys)
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in v):
        raise ValueError("nonfinite or untyped paper number")
    return v


def compute(s):
    f,r=float_fields(s["mechanical"],("force_n","arm_m"))
    v,i,dt=float_fields(s["electrical"],("voltage_v","current_a","window_s"))
    if min(r,v,i,dt)<=0:
        raise ValueError("invalid paper geometry or input interval")
    t0,t1=tuple(s["firmware"][k] for k in ("source_tick","read_tick"))
    if any(type(x) is not int for x in (t0,t1)) or not 0<=t0<=t1:
        raise ValueError("invalid paper time pair")
    force,speed=float_fields(s["simulation"],("torque_nm","speed_rad_s"))
    d,u=float_fields(s["bench"],("delta","bound"))
    if u<0:
        raise ValueError("negative paper bound")
    n,k,m=tuple(s["production"][key] for key in ("entered","recognized","sample_mismatch"))
    if any(type(x) is not int for x in (n,k,m)) or not 0<=m<=k<=n or n<=0:
        raise ValueError("invalid paper denominator")
    return {"mechanical":{"moment_nm":f*r,"state":"paper_calculation"},
            "electrical":{"input_j":v*i*dt,"state":"paper_calculation"},
            "firmware":{"age_tick":t1-t0,"state":"paper_fresh" if t1-t0<=10 else "paper_stale"},
            "simulation":{"signed_power_w":force*speed,"state":"paper_calculation"},
            "bench":{"interval_low":d-u,"interval_high":d+u,
                     "state":"paper_resolved" if abs(d)>u else "paper_unresolved"},
            "production":{"not_observed":n-k,"observed_mismatch":m,
                          "state":("paper_known_sample_mismatch" if m else
                                   ("paper_batch_unproved" if k<n else "paper_all_observed_only"))}}


def matches(a,b):
    return set(a)==set(b) and all(
        math.isclose(x,b[k],rel_tol=0,abs_tol=1e-10) if type(x) in (int,float) and type(b[k]) in (int,float)
        else type(x) is type(b[k]) and x==b[k] for k,x in a.items())


def defend(d):
    if (set(d)!={"scope","sections","expect"} or d["scope"]!="final_paper_only"
            or set(d["sections"])!=DOMAINS or set(d["expect"])!=DOMAINS):
        raise ValueError("incomplete or wrong paper capstone packet")
    observed=compute(d["sections"])
    result={k:{**observed[k],"matches_reference":matches(d["expect"][k],observed[k])}
            for k in sorted(observed)}
    missing=[k for k,v in result.items() if not v["matches_reference"]]
    return {"domains":result,"paper_defense":"reconciled" if not missing else "reference_discrepancy",
            "discrepancies":missing,"physical_product":"not_validated","production_release":False}


if __name__=="__main__":
    p=json.loads(Path(__file__).with_name("capstone.json").read_text(encoding="utf-8"))
    r=defend(p)
    print(json.dumps(r,ensure_ascii=False,sort_keys=True))
    raise SystemExit(0 if r["paper_defense"]=="reconciled" else 1)
