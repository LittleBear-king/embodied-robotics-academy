import json
from pathlib import Path

TRANSITIONS = {
    ("sleep","wake"):"ready", ("ready","dispatch"):"running",
    ("running","sleep"):"sleep", ("running","preempt"):"ready",
}


def replay(c, rows, complete=True):
    if not complete:
        return "unknown", None
    state = "sleep"
    cursor = c["start"]
    ticks = dict.fromkeys(("sleep","ready","running"), 0)
    probe = None
    for task, generation, at, op in rows:
        if (task,generation) != (c["task"],c["round"]):
            return "scope", None
        if not cursor <= at < c["stop"]:
            return "time", None
        step = TRANSITIONS.get((state,op))
        if step is None:
            return "transition", None
        if cursor <= c["probe"] < at:
            probe = state
        ticks[state] += at-cursor
        cursor,state = at,step
    ticks[state] += c["stop"]-cursor
    if cursor <= c["probe"] < c["stop"]:
        probe = state
    return "known", {"ticks":ticks, "probe":probe, "letter":"S" if probe=="sleep" else "R"}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    c = data["contract"]
    for name, events in data["modes"].items():
        print(f"{name}: {replay(c,[[c['task'],c['round'],*event] for event in events])}")
