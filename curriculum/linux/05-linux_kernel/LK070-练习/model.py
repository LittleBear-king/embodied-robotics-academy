"""Offline capstone witnesses only; no OS tasks, actual memory, or concurrency."""
import json
from pathlib import Path


def handoff(policy, steps):
    valid = {"check", "publish", "hint", "arm", "run"}
    if any(x not in valid for x in steps) or len(set(steps)) != len(steps):
        raise ValueError("handoff step")
    ready = armed = material = done = False
    history = []
    for action in steps:
        if action == "publish":
            material = True
            out = "material"
        elif action == "check":
            out = "seen" if material else "empty"
        elif action == "hint":
            ready = ready or armed
            out = "ready" if ready else "unreceived"
        elif action == "arm":
            armed = True
            ready = ready or (policy == "guarded" and material)
            out = "ready" if ready else "waiting"
        else:
            if not armed or not ready:
                out = "not_run"
            elif not material:
                out = "recheck_failed"
            else:
                material, done = False, True
                out = "consumed"
        history.append(out)
    missed = valid <= set(steps) and steps[-1] == "run" and material and not ready
    return dict(history=history, completed=done, issue="missed_progress" if missed else None)


def snapshot(policy, steps):
    w = ("WB", "WX", "WY", "WE")
    r = ("RS", "RX", "RY", "RE")
    if tuple(x for x in steps if x in w) != w or tuple(x for x in steps if x in r) != r or len(steps) != 8:
        raise ValueError("snapshot step")
    sequence = 0
    fields = {"X": 0, "Y": 0}
    proof = None
    draft = []
    for x in steps:
        if x in ("WB", "WE"):
            sequence += 1
        elif x in ("WX", "WY"):
            fields[x[-1]] = 1
        elif x == "RS":
            proof = sequence
        elif x in ("RX", "RY"):
            draft.append(fields[x[-1]])
        elif x == "RE":
            certificate = proof == sequence and sequence % 2 == 0
    public = draft if policy == "unchecked" or certificate else None
    return dict(certificate=certificate, public=public,
                issue="uncertified_output" if public is not None and not certificate else None)


def lifetime(policy, steps):
    valid = {"hold", "return", "close", "use", "retire"}
    if any(x not in valid for x in steps):
        raise ValueError("lifetime step")
    opened, held, retired = True, False, False
    history = []
    issue = None
    for action in steps:
        if action == "hold":
            if opened and not held:
                held, out = True, "held"
            else:
                out = "no_new_claim"
        elif action == "return":
            if held:
                held, out = False, "returned"
            else:
                out = "no_claim"
        elif action == "close":
            opened, out = False, "closed"
        elif action == "use":
            out = "used" if held and not retired else "no_live_claim"
        elif opened or (held and policy == "guarded") or retired:
            out = "not_retired"
        else:
            retired, out = True, "retired"
            if held:
                issue = "retired_with_claim"
        history.append(out)
    return dict(history=history, retired=retired, held=held, issue=issue)


def assess(row):
    if type(row) is not dict or set(row) != {"id", "phase", "policy", "steps"}:
        raise ValueError("fields")
    if (type(row["id"]) is not str or not row["id"] or
            row["policy"] not in ("guarded", "unchecked") or type(row["steps"]) is not list
            or any(type(s) is not str for s in row["steps"])):
        raise ValueError("contract")
    if type(row["phase"]) is not str:
        raise ValueError("phase")
    fn = {"handoff": handoff, "snapshot": snapshot, "lifetime": lifetime}.get(row["phase"])
    if fn is None:
        raise ValueError("phase")
    return fn(row["policy"], row["steps"])


def audit(rows):
    out = {}
    for row in rows:
        result = assess(row)
        if row["id"] in out:
            raise ValueError("duplicate case")
        out[row["id"]] = result
    return out


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
