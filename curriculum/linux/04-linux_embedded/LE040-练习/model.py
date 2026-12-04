"""Paper board-trim handoff only. No external artifacts or devices accessed."""
import json
from pathlib import Path

NAMES = ("identity","config","boot","modules","size","bundle","recovery")
RANK = {"pass":0,"unknown":1,"fail":2}


def combine(gates):
    return ("pass","unknown","fail")[max(RANK[x] for x in gates)]


def check(gates):
    if len(gates) != 7 or set(gates) - RANK.keys():
        raise ValueError("invalid handoff gates")
    return {"pass":"accept","unknown":"hold","fail":"reject"}[combine(gates)]


def tri(value):
    if value is not None and type(value) is not bool:
        raise ValueError("invalid paper evidence")
    return "unknown" if value is None else "pass" if value else "fail"


def compare_tuple(values, expected):
    if values is None:
        return "unknown"
    if (not isinstance(values,list) or len(values) != len(expected)
            or any(type(x) is not str or not x for x in values)):
        raise ValueError("invalid artifact identity")
    return tri(values == expected)


def interval(r):
    if (not isinstance(r,list) or len(r) != 2
            or any(type(n) is not int for n in r) or not 0 <= r[0] <= r[1]):
        raise ValueError("invalid paper range")
    return r


def saving(old, new, minimum):
    interval(old)
    interval(new)
    if type(minimum) is not int:
        raise ValueError("invalid floor")
    bounds = [old[0]-new[1], old[1]-new[0]]
    return ("pass" if bounds[0]>=minimum else "fail" if bounds[1]<minimum else "unknown"), bounds


def evaluate(spec, row):
    if set(row) != {"scope","effective","boot","modules","size","bundle","recovery"}:
        raise ValueError("invalid evidence shape")
    fixed = compare_tuple(row["scope"],spec["scope"])
    gates = {"identity":fixed}
    if fixed != "pass":
        gates.update({k:"unknown" for k in NAMES[1:]})
        return dict(decision=check(list(gates.values())), gates=gates, bound=False)

    before, cfg = spec["old_cfg"], row["effective"]
    changes = None
    if cfg is not None:
        if set(cfg) != set(before) or any(x not in ("n","m","y") for x in cfg.values()):
            raise ValueError("invalid effective config")
        changes = {k:[before[k],cfg[k]] for k in sorted(before) if before[k] != cfg[k]}
    gates["config"] = tri(None if changes is None else
                          changes == spec["allowed"] and cfg == spec["new_cfg"])

    boot = row["boot"]
    if len(boot) != 3:
        raise ValueError("invalid boot evidence")
    gates["boot"] = combine(tri(v) for v in boot)
    gates["modules"] = tri(row["modules"])

    size = row["size"]
    same_scope = tri(size["same_scope"])
    delta = None
    gates["size"] = "unknown"
    if same_scope == "pass" and size["old"] is not None and size["new"] is not None:
        gates["size"],delta = saving(size["old"],size["new"],spec["saving"])

    pkg = row["bundle"]
    expected = spec["bundle"]
    bundle_parts = dict(built=compare_tuple(pkg["built"],expected[:3]),
                        packed=compare_tuple(pkg["packed"],expected),
                        readback=compare_tuple(pkg["readback"],expected))
    gates["bundle"] = combine(bundle_parts.values())

    restore = row["recovery"]
    restore_parts = dict(identity=compare_tuple(restore["restored"],spec["restored"]),
                         data=tri(restore["data"]))
    gates["recovery"] = combine(restore_parts.values())
    return dict(decision=check(list(gates.values())),gates=gates,bound=True,delta=delta,
                changes=changes,bundle_parts=bundle_parts,restore_parts=restore_parts)


if __name__ == "__main__":
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        report = evaluate(packet["spec"],{**packet["base"],**case["changes"]})
        print(json.dumps(dict(name=case["name"],**report),sort_keys=True))
