from itertools import count
import json
from pathlib import Path

STAGES = ("createRuntime", "createContainer", "startContainer", "poststart", "poststop")
PLAN = dict(zip(STAGES, (("r1", "r2"), ("c1",), ("s1", "s2"), ("a1", "a2"), ("z1", "z2"))))
KNOWN = set(sum(PLAN.values(), ()))
OWN = ("ticket", "view")
BUDGET = {"stop_timeout", "blocked", "bad_receipt"}


def replay(case):
    generation = case["generation"]
    failures = case.get("failures", {})
    recovery = case.get("recovery", "")
    if (type(generation) is not int or generation <= 0 or
            any(k not in KNOWN or type(v) is not int or not 1 <= v <= 125
                for k, v in failures.items()) or
            (recovery and recovery not in BUDGET)):
        raise ValueError("invalid fixture")
    state = "new"
    history = [state]
    obligations = []
    receipts = []
    shared = ["catalog"]
    visited = []
    warnings = []
    first = None
    ever_ran = False
    ready = False
    stop_confirmed = False
    serial = count(1)

    def move(s):
        nonlocal state
        state = s
        history.append(s)

    def hook(stage):
        for name in PLAN[stage]:
            rc = failures.get(name, 0)
            visited.append([next(serial), stage, name, rc])
            if rc:
                if stage == "poststop":
                    warnings.append([name, rc])
                else:
                    return [stage, name, rc]
        return None

    move("creating")
    obligations.extend(OWN)
    for stage in STAGES[:4]:
        if stage == "startContainer":
            move("created")
            move("starting")
        if stage == "poststart":
            ever_ran = True
            move("ran-unaccepted")
        first = hook(stage)
        if first is not None:
            move("rollback")
            break
    if first is None:
        ready = True
        move("accepted")
        move("planned-close")

    if ever_ran and recovery == "stop_timeout":
        move("pending-stop")
    else:
        stop_confirmed = ever_ran
        move("stopped" if ever_ran else "never-ran")
        while obligations:
            obj = obligations[-1]
            if recovery == "blocked" and obj == "ticket":
                move("pending-core")
                break
            confirmed_generation = generation
            if recovery == "bad_receipt" and obj == "view":
                confirmed_generation -= 1
            receipts.append([obj, confirmed_generation, confirmed_generation == generation])
            if confirmed_generation != generation:
                move("pending-core")
                break
            obligations.pop()
        if not obligations:
            move("core-removed")
            hook("poststop")
            move("closed-warning" if warnings else "closed")

    return {"application_rc": 30 if first else 0,
            "close_rc": 40 if obligations else 0,
            "first": first, "warnings": warnings, "states": history,
            "visited": [row[2] for row in visited],
            "visit_ledger": visited,
            "ever_ran": ever_ran, "accepted": ready,
            "stop_confirmed": stop_confirmed, "receipts": receipts,
            "open": obligations, "shared": shared}


def load_cases():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    for sample in load_cases():
        out = replay(sample)
        print(sample["name"], out["states"][-1], out["application_rc"], out["close_rc"],
              out["first"], out["warnings"], out["open"])
