"""J096 offline toy regression matrix; no physical maintenance."""
import json
from pathlib import Path

COMMON={"identity","unchanged_guard_paper"}
DEPENDENCIES={"board":{"interface_semantics","power_paper","command_direction"},
              "transmission":{"geometry_chain","signed_backdrive","lash_paper","thermal_scope"},
              "sensor":{"datum_trace","zero_ref","signed_response","observed_timing"}}
STATE={"replayed","missing","failed"}


def review(row):
    if set(row)!={"before","after","changed","evidence"} or (row["before"],row["after"])!=("paper-r04","paper-r05"):
        raise ValueError("unreviewed paper revision pair")
    names=row["changed"]
    if not names or len(set(names))!=len(names) or set(names)-set(DEPENDENCIES):
        raise ValueError("unknown, repeated, or missing change class")
    needed=set(COMMON)
    for name in names:
        needed.update(DEPENDENCIES[name])
    given=row["evidence"]
    out={}
    for k in sorted(needed):
        record=given.get(k)
        if record is None:
            out[k]="missing"
        elif set(record)!={"state","revision"} or record["state"] not in STATE:
            raise ValueError("bad replay declaration")
        elif record["revision"]!=row["after"]:
            out[k]="wrong_revision"
        else:
            out[k]=record["state"]
    return {"changed":sorted(names),"required":out,
            "ignored_extras":sorted(set(given)-needed),
            "paper_complete":all(s=="replayed" for s in out.values()),
            "physical_upgrade":False,"permission_to_use":False}


if __name__=="__main__":
    record=json.loads(Path(__file__).with_name("changes.json").read_text())
    for k,v in record.items():
        print(k,json.dumps(review(v),sort_keys=True,ensure_ascii=False))
