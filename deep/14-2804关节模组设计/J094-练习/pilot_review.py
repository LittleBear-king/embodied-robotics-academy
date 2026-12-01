"""J094 descriptive paper statistics; no real process capability, production or release."""
from pathlib import Path
from statistics import mean, stdev
from math import isfinite
import json

LOW,HIGH=9.5,10.5


def batch(row, occupied):
    n=row["entered"]
    vals=[]
    for rec in row["measurements"]:
        key,value=rec["id"],rec["result"]
        if not isinstance(key,str) or not key or key in occupied:
            raise ValueError("duplicate or missing paper unit identity")
        occupied.add(key)
        if type(value) not in (int,float) or not isfinite(value):
            raise ValueError("bad paper observation")
        vals.append(value)
    if type(n) is not int or not 0<len(vals)<=n:
        raise ValueError("invalid batch denominator")
    passed=sum(LOW<=x<=HIGH for x in vals)
    result={"entered":n,"observed":len(vals),"paper_in_bounds":passed,
            "paper_out_of_bounds":len(vals)-passed,"unobserved":n-len(vals),
            "observed_fraction":passed/len(vals),"descriptive_cp":None,"descriptive_cpk":None}
    if row["revision"]!="paper-R2" or row["units"]!="paper_dimension":
        state="incomparable_scope"
        result.update(paper_in_bounds=None,paper_out_of_bounds=None,observed_fraction=None)
    elif n!=len(vals):
        state="incomplete_input"
    elif row["stable_process_evidence"]!="synthetic_declared" or len(vals)<5:
        state="insufficient_process_evidence"
    else:
        m,s=mean(vals),stdev(vals)
        if s==0:
            state="no_resolved_spread"
        else:
            state="paper_descriptive_indices_only"
            result.update(descriptive_cp=(HIGH-LOW)/(6*s),
                          descriptive_cpk=min(HIGH-m,m-LOW)/(3*s),
                          mean=m,sample_sd=s)
    return {"state":state,**result}


def review(doc):
    if doc["scope"]!="paper_only":
        raise ValueError("not the teaching packet")
    f=doc["first_piece"]
    first_ok=(type(f["structural_reference"]) is bool and f["structural_reference"]
               and f["revision"]=="paper-R2")
    seen={f["id"]}
    rows={}
    for b in doc["batches"]:
        k=b["name"]
        if k in rows or not k:
            raise ValueError("duplicate or empty batch name")
        rows[k]=batch(b,seen)
    if not rows:
        raise ValueError("missing paper batches")
    return {"first_piece_paper_reference":first_ok,"batches":rows,
            "real_production":False,"real_process_capability_established":False}


if __name__=="__main__":
    x=json.loads(Path(__file__).with_name("pilot.json").read_text())
    print(json.dumps(review(x),sort_keys=True,ensure_ascii=False))
