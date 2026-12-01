"""J092 incoming evidence training; neither sampling plan nor real lot release."""
from decimal import Decimal as D
import json
from pathlib import Path

LOW,HIGH=D("9.90"),D("10.10")


def sample(item):
    x,u=D(item["value"]),D(item["half"])
    if not x.is_finite() or not u.is_finite() or u<0:
        raise ValueError("invalid paper measurement")
    lower,upper=x-u,x+u
    if lower>=LOW and upper<=HIGH:
        status="in_paper_bounds"
    elif upper<LOW or lower>HIGH:
        status="paper_nonconforming"
    else:
        status="paper_uncertain_boundary"
    return {"state":status,"range":[str(lower),str(upper)]}


def assess(lot):
    if (set(lot)!={"lot","declared_revision","supplier_statement","requested_substitution",
                    "datum","declared_count","measurements"}
            or type(lot["supplier_statement"]) is not bool or type(lot["requested_substitution"]) is not bool
            or type(lot["declared_count"]) is not int or lot["declared_count"]<=0):
        raise ValueError("invalid paper lot contract")
    items=lot["measurements"]
    ids=[x["id"] for x in items]
    if not all(ids) or len(set(ids))!=len(ids) or len(ids)>lot["declared_count"]:
        raise ValueError("duplicate, empty or impossible sample list")
    notes={x["id"]:sample(x) for x in items}
    states={x["state"] for x in notes.values()}
    if lot["requested_substitution"]:
        state="paper_substitution_blocked"
    elif not lot["supplier_statement"]:
        state="paper_missing_supplier_scope"
    elif (lot["declared_revision"],lot["datum"])!=("R2","paper-datum-A"):
        state="paper_revision_or_datum_mismatch"
    elif len(notes)<3:
        state="paper_insufficient_observations"
    elif "paper_nonconforming" in states:
        state="paper_sample_nonconforming"
    elif "paper_uncertain_boundary" in states:
        state="paper_sample_unresolved"
    else:
        state="paper_observed_subset_matches"
    return {"lot":lot["lot"],"declared":lot["declared_count"],"observed":len(notes),
            "not_observed":lot["declared_count"]-len(notes),"paper_status":state,
            "sample_details":notes,"physical_lot_release":False,"physical_substitution":False}


if __name__=="__main__":
    data=json.loads(Path(__file__).with_name("incoming.json").read_text(encoding="utf-8"))
    for name,one in data.items():
        print(name,json.dumps(assess(one),sort_keys=True,ensure_ascii=False))
