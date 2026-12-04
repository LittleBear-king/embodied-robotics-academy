import json
from pathlib import Path

COLORS = {"blue", "green", "amber"}
BUDGET = 3


def replay(case, guard=("wish", "view")):
    w, a = case["initial"]
    if w not in COLORS or a not in COLORS:
        raise ValueError("initial")
    wi, ai = 1, 1
    trace = []
    writes = []
    for i, batch in enumerate(case["rounds"][:BUDGET], 1):
        snap = (wi, w, ai, a)
        plan = None if w == a else w
        for tag, value in batch:
            if value not in COLORS:
                raise ValueError("color")
            if tag == "wish":
                wi, w = wi + 1, value
            elif tag == "view":
                ai, a = ai + 1, value
            else:
                raise ValueError("tag")
        before = (wi, w, ai, a)
        changed = [k for k, x, y in (("wish", snap[0], wi), ("view", snap[2], ai)) if x != y]
        if any(k in guard for k in changed):
            result = "retry"
        elif plan is None:
            result = "equal"
        else:
            a, ai = plan, ai + 1
            writes.append([i, plan, snap[0], snap[2]])
            result = "applied"
        trace.append({"round": i, "snapshot": snap, "before": before,
                      "changed": changed, "plan": plan, "result": result,
                      "after": (wi, w, ai, a)})
        if result != "retry":
            return {"end": result, "trace": trace, "writes": writes}
    return {"end": "budget" if len(trace) == BUDGET else "incomplete",
            "trace": trace, "writes": writes}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    for case in load():
        print(case["name"], json.dumps(replay(case), ensure_ascii=False))
