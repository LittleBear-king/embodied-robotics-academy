"""Fictional configuration recipe audit. No Kconfig, device or Git entry points."""
from hashlib import sha256
import json
from pathlib import Path

TRI = "nmy"
KEYS = {"CORE", "BUS", "FS", "DIAG"}
TARGET = dict(CORE="y", BUS="y", FS="y", DIAG="n")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def step_list(fragments):
    return [[frag["name"], sha256(canonical(frag)).hexdigest()] for frag in fragments]


class Denied(ValueError):
    pass


def merge(fragments):
    records, names, log = {}, set(), []
    for row in fragments:
        if (set(row) != {"name", "writes", "replace"} or type(row["name"]) is not str
                or not row["name"] or not isinstance(row["writes"], dict)
                or not isinstance(row["replace"], dict)):
            raise ValueError("invalid fragment")
        name, writes, permits = row["name"], row["writes"], row["replace"]
        if name in names or set(writes) - KEYS or set(permits) - KEYS:
            raise ValueError("duplicate name or unsupported symbol")
        names.add(name)
        used = set()
        for key, new in sorted(writes.items()):
            if type(new) is not str or new not in tuple(TRI):
                raise ValueError("invalid tristate")
            previous = records.get(key)
            if previous is not None and previous[1] != new:
                if permits.get(key) != previous:
                    raise Denied(name + ":" + key + ":override")
                used.add(key)
            records[key] = [name, new]
            log.append(dict(symbol=key, old=previous, new=records[key]))
        if set(permits) != used:
            raise Denied(name + ":unused-permit")
    return records, log


def evaluate(raw):
    if set(raw) != KEYS or any(type(v) is not str or v not in tuple(TRI) for v in raw.values()):
        raise ValueError("invalid request map")
    core = TRI.index(raw["CORE"])
    bus = min(core, TRI.index(raw["BUS"]))
    fs = min(core, TRI.index(raw["FS"]))
    diag = min(bus, TRI.index(raw["DIAG"]))
    return dict(CORE=TRI[core], BUS=TRI[bus], FS=TRI[fs], DIAG=TRI[diag])


def replay(context, given, plan):
    if context != plan["context"]:
        return dict(stage="identity", status="reject")
    if step_list(given) != plan["steps"]:
        return dict(stage="plan", status="reject")
    try:
        records, history = merge(given)
    except Denied as exc:
        return dict(stage="merge", status="reject", reason=str(exc))
    raw = {name: records.get(name, ["default", "n"])[1] for name in sorted(KEYS)}
    effective = evaluate(raw)
    clipped = {k: [v, effective[k]] for k, v in raw.items() if v != effective[k]}
    return dict(stage="effective", status="pass" if effective == TARGET else "reject",
                requested=raw, effective=effective, clipped=clipped, history=history, owners=records)


if __name__ == "__main__":
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        given = [packet["catalog"][k] for k in case["supply"]]
        out = replay(case.get("context", packet["context"]), given, packet["plans"][case["plan"]])
        print(json.dumps(dict(name=case["name"], **out), sort_keys=True))
