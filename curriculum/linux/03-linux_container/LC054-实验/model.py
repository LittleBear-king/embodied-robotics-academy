import json
from pathlib import Path

REQUIRED = ("catalog", "index")
LIMITS = (0, 2, 5)


def replay(case):
    policy = case["version"]
    trace = []
    for attempt, rows in enumerate(case["probes"], 1):
        if attempt > len(LIMITS):
            break
        t = LIMITS[attempt-1]
        slots = {key: [] for key in REQUIRED}
        rejected = []
        for key, rev, slot, age, outcome in rows:
            if key not in REQUIRED:
                rejected.append([key,"optional"])
            elif rev != policy:
                rejected.append([key,"version"])
            elif slot != attempt:
                rejected.append([key,"old-attempt"])
            elif type(age) is not int or not 0 <= age <= min(t, 1):
                rejected.append([key,"time"])
            elif outcome not in ("ready","not-ready","timeout","alive"):
                raise ValueError("probe result")
            else:
                slots[key].append(outcome)
        votes = {}
        for key, entries in slots.items():
            votes[key] = entries[0] if len(entries) == 1 and entries[0] in ("ready","not-ready") else "unknown"
        difference = ("different" if "not-ready" in votes.values() else
                      "equal" if all(v=="ready" for v in votes.values()) else "unknown")
        action = ("admit" if difference=="equal" else
                  "exhausted" if attempt==len(LIMITS) else "retry")
        trace.append([attempt,t,votes,difference,action,rejected])
        if action != "retry":
            break
    return dict(end=trace[-1][4] if trace and trace[-1][4]!="retry" else "open",
                expected=dict.fromkeys(REQUIRED,"ready"),trace=trace)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    for case in load():
        print(case["name"], json.dumps(replay(case)))
