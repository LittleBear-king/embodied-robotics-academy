"""LC074: synthetic ordered evidence only, never interacts with a VM."""
import json
from pathlib import Path

STAGES = ("topology", "guest", "front", "back", "notify", "application")
OK = ("attached", "submitted", "accepted", "done", "sent", "adopted")
VALID = dict(zip(STAGES, map(set, ((v,) for v in OK))))
VALID["back"].add("refused")

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def evaluate(identity, expected_identity, channels, attempt, events, end):
    if type(end) is not int or end < 0:
        raise ValueError("invalid cutoff")
    if len(identity) != 4 or any(not isinstance(s, str) or not s for s in identity):
        raise ValueError("invalid identity")
    if tuple(identity) != tuple(expected_identity):
        return ("foreign", None)
    if len(channels) != len(set(channels)) or not set(channels) <= set(STAGES):
        raise ValueError("invalid channels")
    seen = {}
    for rid, stage, tick, state in events:
        if rid != attempt:
            continue
        if stage not in VALID or state not in VALID[stage] or type(tick) is not int or tick < 0:
            raise ValueError("invalid event")
        if stage not in channels:
            raise ValueError("event on undeclared channel")
        if tick >= end:
            continue
        if stage in seen:
            return ("conflict", None)
        seen[stage] = (tick, state)
    ordered = [seen[s][0] for s in STAGES if s in seen]
    if any(a >= b for a, b in zip(ordered, ordered[1:])):
        return ("conflict", None)
    for stage, ok in zip(STAGES, OK):
        if stage not in seen:
            return ("unknown:" + stage, None)
        if seen[stage][1] != ok:
            return ("refused:" + stage, None)
    return ("complete", seen["application"][0] - seen["guest"][0])

def report():
    d = load()
    for a in d["attempts"]:
        tag, ticks = evaluate(d["identity"], d["identity"], d["channels"], a, d["events"], 30)
        print(a, tag, "-" if ticks is None else ticks)
    print("real_qemu_measurement=NOT_RUN")

if __name__ == "__main__":
    report()
