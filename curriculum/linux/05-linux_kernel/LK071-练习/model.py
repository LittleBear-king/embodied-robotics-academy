"""One paper device and driver, no module/kernel/device actions."""
import json
from pathlib import Path

RESOURCES = {"clock", "buffer"}


def identity(v):
    if type(v) is not list or len(v) != 3 or any(type(s) is not str or not s for s in v):
        raise ValueError("identity")
    return tuple(v)


def resource_list(v):
    if (type(v) is not list or any(type(x) is not str or x not in RESOURCES for x in v)
            or len(set(v)) != len(v)):
        raise ValueError("resources")
    return set(v)


def assess(row):
    if type(row) is not dict or set(row) != {"id", "device", "driver", "need", "busy", "steps"}:
        raise ValueError("fields")
    if (type(row["id"]) is not str or not row["id"] or type(row["steps"]) is not list
            or any(type(x) is not str for x in row["steps"])):
        raise ValueError("contract")
    dev, drv = identity(row["device"]), identity(row["driver"])
    required, busy = resource_list(row["need"]), resource_list(row["busy"])
    if not required:
        raise ValueError("need")
    match = dev[:2] == drv[:2]
    stage = "available"
    owned = set()
    history = []
    for step in row["steps"]:
        if step == "propose":
            if stage != "available":
                reply = "wrong_stage"
            elif not match:
                reply = "no_match"
            else:
                stage, reply = "probing", "candidate"
        elif step in RESOURCES:
            if stage != "probing" or step not in required:
                reply = "not_claimable"
            elif step in busy:
                reply = "external_busy"
            elif step in owned:
                reply = "already_held"
            else:
                owned.add(step)
                reply = "tentative"
        elif step == "finish":
            if stage != "probing":
                reply = "wrong_stage"
            elif owned == required:
                stage, reply = "bound", "bound"
            else:
                owned.clear()
                stage, reply = "available", "rolled_back"
        elif step == "detach":
            if stage != "bound":
                reply = "wrong_stage"
            else:
                owned.clear()
                stage, reply = "available", "detached"
        elif step == "withdraw":
            if stage != "available":
                reply = "wrong_stage"
            else:
                stage, reply = "withdrawn", "withdrawn"
        else:
            raise ValueError("unknown step")
        history.append(dict(outcome=reply, stage=stage, held=sorted(owned)))
    return dict(basic_match=match, stage=stage, held=sorted(owned), externally_busy=sorted(busy),
                history=history)


def audit(rows):
    out = {}
    for row in rows:
        result = assess(row)
        if row["id"] in out:
            raise ValueError("duplicate id")
        out[row["id"]] = result
    return out


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
