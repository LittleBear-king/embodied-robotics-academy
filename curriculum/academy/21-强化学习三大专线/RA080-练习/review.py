"""A deterministic source-to-report trace for a purely synthetic dispute."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

CASE=Path(__file__).with_name("case.json")


def mean(xs):
    v=list(xs)
    if not v:
        raise ValueError("no mean for an empty set")
    return sum(map(F,v))/len(v)


def validate(case):
    tasks,rows=case["tasks"],case["blocks"]
    ids=[k for group in tasks.values() for k in group]
    if not tasks or any(not group for group in tasks.values()) or len(set(ids))!=len(ids):
        raise ValueError("empty task or duplicate planned block")
    if set(rows)-set(ids):
        raise ValueError("unplanned block")
    if any(type(r["a_pass"])!=bool or type(r["b_pass"])!=bool for r in rows.values()):
        raise ValueError("invalid observed terminal state")
    if case["metric"]["primary"]!="equal_task" or not case["metric"]["higher_is_better"]:
        raise ValueError("this fixture expects the frozen primary metric")
    if case["metric"]["fail_limit"]!=0:
        raise ValueError("this fixture admits no new unmitigated gate failures")
    return tasks,rows


def score(case,flat=False,legacy_omit_failure=False):
    tasks,rows=validate(case)
    per_task={}
    for task,ids in tasks.items():
        local=[F(rows[k]["b"])-F(rows[k]["a"]) for k in ids if k in rows and
               (not legacy_omit_failure or rows[k]["b_pass"])]
        if len(local)!=len(ids) and not legacy_omit_failure:
            return None
        per_task[task]=local
    if flat:
        return mean(x for local in per_task.values() for x in local)
    return mean(mean(local) for local in per_task.values())


def fixed_scope_bounds(case):
    tasks,rows=validate(case)
    lo,hi=case["missing_delta_support"]
    if lo>hi:
        raise ValueError("reversed declared support")
    answer=[]
    for fill in (lo,hi):
        answer.append(mean(mean(rows[k]["b"]-rows[k]["a"] if k in rows else fill
                                for k in ids) for ids in tasks.values()))
    return tuple(answer)


def gate(case):
    tasks,rows=validate(case)
    bad=tuple(sorted(k for k,row in rows.items() if row["a_pass"] and not row["b_pass"]))
    missing=tuple(sorted({k for part in tasks.values() for k in part}-set(rows)))
    return ("reject" if bad else "unknown" if missing else "pass",bad,missing)


def report(raw):
    base=json.loads(raw)
    derivative=deepcopy(base)
    del derivative["blocks"]["r2"]
    changed=deepcopy(base)
    changed["protocol"]["version"]="synthetic-task-v2"
    changed["blocks"]["r2"].update(b=7,b_pass=True)
    effects={(tag,rule):score(obj,flat=rule=="flat",legacy_omit_failure=tag=="legacy")
             for tag,obj in (("complete",base),("legacy",base),("new_contract",changed))
             for rule in ("equal_task","flat")}
    return {
        "input_sha256":sha256(raw).hexdigest(),
        "fixed_plan_blocks":sum(map(len,base["tasks"].values())),
        "effects":{"|".join(key):str(value) for key,value in effects.items()},
        "gate_baseline_contract":gate(base),
        "missing_scenario_primary_score":score(derivative),
        "missing_scenario_bounds":[str(x) for x in fixed_scope_bounds(derivative)],
        "missing_scenario_gate":gate(derivative),
        "different_environment_not_an_identical_repeat":[base["protocol"]["version"],changed["protocol"]["version"]],
        "scope":base["scope"],
    }


if __name__=="__main__":
    print(json.dumps(report(CASE.read_bytes()),ensure_ascii=False,sort_keys=True))
