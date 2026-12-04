"""Classify evidence for declared episodes in a synthetic classroom log."""
import json
from pathlib import Path

STAGES = ("sleep", "notice", "runnable", "running", "condition", "visible")
EDGES = (
    ("sleep", "notice"), ("notice", "runnable"),
    ("runnable", "running"), ("running", "condition"), ("condition", "visible"),
    ("notice", "visible"),
)
# A false predicate cannot have a visible result for the same synthetic episode.
# It may lead to a new episode in a higher-level model, not implemented here.

def interval(a, b):
    lo, hi = b[0] - a[1], b[1] - a[0]
    state = ("reversed" if hi < 0 else "unresolved" if lo < 0
             else "after" if lo > 0 else "not_before")
    return {"state": state, "delta": [lo, hi]}

def evaluate(window, plan, rows):
    lo, hi = window
    if type(lo) is not int or type(hi) is not int or lo >= hi:
        raise ValueError("window")
    slots = {}
    for task, episode in plan:
        if not isinstance(task, str) or not task.strip() or type(episode) is not int or episode < 0:
            raise ValueError("plan")
        if (task, episode) in slots:
            raise ValueError("duplicate plan key")
        slots[(task, episode)] = {s: [] for s in STAGES}
    unplanned = 0
    for task, episode, stage, start, end, predicate in rows:
        if (not isinstance(task, str) or not task.strip()
                or type(episode) is not int or episode < 0 or stage not in STAGES
                or type(start) is not int or type(end) is not int or not lo <= start <= end < hi
                or (type(predicate) is not bool if stage == "condition" else predicate is not None)):
            raise ValueError("row")
        key = task, episode
        if key not in slots:
            unplanned += 1
            continue
        slots[key][stage].append(((start, end), predicate))

    episodes = []
    for (task, episode), data in sorted(slots.items()):
        status, found = {}, {}
        for stage, entries in data.items():
            status[stage] = "unique" if len(entries) == 1 else "missing" if not entries else "duplicate"
            if len(entries) == 1:
                found[stage] = entries[0]
        edges = {}
        for a, b in EDGES:
            key = a + "->" + b
            if a not in found or b not in found:
                edges[key] = {"state": "missing_unique_endpoint", "delta": None}
            else:
                edges[key] = interval(found[a][0], found[b][0])
        value = found.get("condition", (None, None))[1]
        if value is False and "visible" in found:
            decision = "conflicting_predicate"
        elif any(x["state"] == "reversed" for x in edges.values()):
            decision = "conflicting_order"
        elif value is False:
            decision = "false_predicate_observed"
        elif any(x != "unique" for x in status.values()):
            decision = "incomplete"
        elif any(x["state"] == "unresolved" for x in edges.values()):
            decision = "unresolved_order"
        else:
            decision = "full_chain"
        episodes.append({"task": task, "episode": episode, "slots": status,
                         "edges": edges, "predicate": value, "decision": decision})
    return {"episodes": episodes, "unplanned_rows": unplanned}

def report():
    path = Path(__file__).with_name("cases.json")
    return {k: evaluate(**v) for k, v in json.loads(path.read_text(encoding="utf-8")).items()}

if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, ensure_ascii=False))
