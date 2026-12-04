"""Synthetic capstone only: no host, network, device or Git inquiry."""
from pathlib import Path
import json

KINDS = ("identity", "source", "boot", "memory", "schedule", "life", "undo", "replay")
EXPECTED = ["candidate-2", "image-paper-B", "machine-paper-1"]
STATES = {"pass", "unknown", "fail"}


def outcome(items):
    if len(items) != 8 or set(items) - STATES:
        raise ValueError("invalid gate verdict")
    rank = {"pass": 0, "unknown": 1, "fail": 2}
    return ("accept", "hold", "reject")[max(rank[item] for item in items)]


def check_interval(bounds):
    if (not isinstance(bounds, list) or len(bounds) != 2
            or any(type(x) is not int for x in bounds) or bounds[0] > bounds[1]):
        raise ValueError("invalid interval")


def upper(bounds, cap):
    check_interval(bounds)
    return "pass" if bounds[1] <= cap else "fail" if bounds[0] > cap else "unknown"


def difference(base, trial, cap):
    check_interval(base)
    check_interval(trial)
    diff = [trial[0] - base[1], trial[1] - base[0]]
    return upper(diff, cap), diff


def measurement(row, cap):
    if set(row) != {"aligned", "base", "trial"} or (row["aligned"] is not None and type(row["aligned"]) is not bool):
        raise ValueError("invalid comparison")
    if row["aligned"] is not True:
        return dict(status="unknown", reason="scope-not-aligned", diff=None)
    if row["base"] is None or row["trial"] is None:
        return dict(status="unknown", reason="missing-interval", diff=None)
    state, diff = difference(row["base"], row["trial"], cap)
    return dict(status=state, reason="bounded-difference", diff=diff)


def boolean_gate(values, n):
    if (not isinstance(values, list) or len(values) != n
            or any(x is not None and type(x) is not bool for x in values)):
        raise ValueError("invalid evidence triad")
    return "fail" if False in values else "unknown" if None in values else "pass"


def tag(state, reason):
    return dict(status=state, reason=reason)


def assess(row):
    if set(row) != set(KINDS):
        raise ValueError("invalid case fields")
    identity = row["identity"]
    if identity is not None and (not isinstance(identity, list) or len(identity) != 3
                                 or any(type(x) is not str or not x for x in identity)):
        raise ValueError("invalid identity")
    state = "unknown" if identity is None else "pass" if identity == EXPECTED else "fail"
    gates = {"identity": tag(state, "packet-identity")}
    if state != "pass":
        gates.update({k: tag("unknown", "unbound-to-candidate") for k in KINDS[1:]})
    else:
        source = row["source"]
        if source not in STATES:
            raise ValueError("invalid source verdict")
        boot = row["boot"]
        undo = row["undo"]
        if (not isinstance(undo, list) or len(undo) != 3
                or undo[2] not in ("clean", "held", None)):
            raise ValueError("invalid undo evidence")
        debt = {"clean": True, "held": False, None: None}[undo[2]]
        gates.update(source=tag(source, "source-review"),
                     boot=tag("unknown" if boot is None else upper(boot, 11), "boot-deadline"),
                     memory=measurement(row["memory"], 1),
                     schedule=measurement(row["schedule"], 2),
                     life=tag(boolean_gate(row["life"], 3), "closed-withdrawn-released"),
                     undo=tag(boolean_gate([*undo[:2], debt], 3), "fault-old-baseline-new-debt"),
                     replay=tag(boolean_gate(row["replay"], 3), "normal-optimized-independent"))
    return dict(decision=outcome([gate["status"] for gate in gates.values()]), gates=gates)


def main():
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        report = assess({**packet["baseline"], **case["changes"]})
        print(json.dumps(dict(name=case["name"], **report), sort_keys=True))


if __name__ == "__main__":
    main()
