"""Paper waiting and predicate recheck. No processes, kernel operations, or sleeps."""
import json
from pathlib import Path


def assess(row):
    if set(row) != {"id", "policy", "steps"}:
        raise ValueError("fields")
    if (type(row["id"]) is not str or not row["id"] or
            row["policy"] not in ("guarded", "unchecked") or type(row["steps"]) is not list):
        raise ValueError("contract")
    stage = "idle"
    item = False
    trace = []
    for step in row["steps"]:
        if step == "probe":
            out = "present" if item else "empty"
        elif step == "publish":
            out = "slot_full" if item else "published"
            item = True
        elif step == "register":
            if stage != "idle":
                out = "already_registered"
            elif row["policy"] == "guarded" and item:
                stage, out = "ready", "found_on_recheck"
            else:
                stage, out = "parked", "parked"
        elif step == "notify":
            if stage == "parked":
                stage, out = "ready", "made_ready"
            elif stage == "ready":
                out = "already_ready"
            else:
                out = "no_parked_reader"
        elif step == "dispatch":
            if stage != "ready":
                out = "not_ready"
            elif item:
                stage, item, out = "done", False, "consumed"
            else:
                stage, out = "parked", "condition_false"
        elif step == "other_take":
            out = "other_consumed" if item else "other_empty"
            item = False
        else:
            raise ValueError("unknown step")
        trace.append(dict(outcome=out, stage=stage, item=item))
    return dict(stage=stage, item=item, trace=trace)


def audit(rows):
    result = {}
    for row in rows:
        out = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate id")
        result[row["id"]] = out
    return result


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
