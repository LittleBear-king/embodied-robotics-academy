"""Frozen synthetic release cards only. Not a Git client or signature verifier."""
from pathlib import Path
import json

STATUS = {"pass", "hold", "reject"}
ROW = {"id", "end", "burden", "pin", "observed", "integration", "channel",
       "trusted", "boards", "fixes", "rollback"}


def status(value):
    if value is not None and type(value) is not bool:
        raise ValueError("invalid evidence")
    return "hold" if value is None else "pass" if value else "reject"


def bundle(gates):
    if len(gates) != 7 or set(gates) - STATUS:
        raise ValueError("invalid gate vector")
    rank = {"pass": 0, "hold": 1, "reject": 2}
    return ("pass", "hold", "reject")[max(rank[s] for s in gates)]


def horizon(end, need):
    if type(need) is not int or need < 0 or (end is not None and (type(end) is not int or end < 0)):
        raise ValueError("invalid month")
    return status(None if end is None else end >= need)


def member_set(values):
    if (not isinstance(values, list) or any(type(x) is not str or not x for x in values)
            or len(set(values)) != len(values)):
        raise ValueError("invalid member set")
    return set(values)


def coverage(values, needed):
    required = member_set(needed)
    if values is None:
        return "hold", None
    missing = sorted(required - member_set(values))
    return status(not missing), missing


def identity(values):
    if (not isinstance(values, list) or len(values) != 4
            or any(type(x) is not str or not x for x in values)):
        raise ValueError("invalid identity")
    return values


def evaluate(row, req):
    if (set(row) != ROW or set(req) != {"end", "boards", "fixes"}
            or type(row["id"]) is not str or not row["id"]
            or type(row["burden"]) is not int or row["burden"] < 0
            or row["channel"] not in ("stable", "rc", None)):
        raise ValueError("invalid release card")
    pin = identity(row["pin"])
    seen = identity(row["observed"]) if row["observed"] is not None else None
    trust = status(row["trusted"])
    mismatch = ([] if seen is None else
                [k for k, a, b in zip(("origin", "tag", "note", "commit"), pin, seen) if a != b])
    tag = "reject" if mismatch or trust == "reject" else "hold" if seen is None else trust

    integration = row["integration"]
    if integration is None:
        integ = "hold"
    elif isinstance(integration, list) and len(integration) == 2 and type(integration[0]) is str and integration[0]:
        state = status(integration[1])
        integ = state if integration[0] == pin[-1] else "hold"
    else:
        raise ValueError("invalid integration record")

    board, missing_boards = coverage(row["boards"], req["boards"])
    fix, missing_fixes = coverage(row["fixes"], req["fixes"])
    gates = dict(channel=status(None if row["channel"] is None else row["channel"] == "stable"),
                 pin=tag, horizon=horizon(row["end"], req["end"]),
                 board=board, fix=fix, integration=integ, rollback=status(row["rollback"]))
    return dict(id=row["id"], decision=bundle(list(gates.values())), gates=gates,
                mismatch=mismatch, missing_boards=missing_boards, missing_fixes=missing_fixes,
                margin=None if row["end"] is None else row["end"] - req["end"])


def select(packet):
    advice, eligible, ids = [], [], set()
    for delta in packet["cases"]:
        row = {**packet["common"], **delta}
        decision = evaluate(row, packet["requirements"])
        if row["id"] in ids:
            raise ValueError("duplicate candidate")
        ids.add(row["id"])
        advice.append(decision)
        if decision["decision"] == "pass":
            eligible.append((row["burden"], -row["end"], row["id"]))
    return dict(qualified=[item[-1] for item in sorted(eligible)], cards=advice)


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    print(json.dumps(select(data), sort_keys=True))
