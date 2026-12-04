"""Evaluate only fictional evidence rows from a local attachment."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def audit(doc, key, attempt, end):
    if type(end) is not int or end < 0:
        raise ValueError("bad cutoff")
    if key != doc["key"]:
        return "foreign", None
    direction = doc["attempts"][attempt]
    order = doc["stages"][direction]
    rows = {}
    for name, way, tick, stage, state in doc["events"]:
        if name != attempt:
            continue
        if way != direction or stage not in order or type(tick) is not int or tick < 0:
            raise ValueError("bad coordinates")
        if state != "seen" and not (state == "refused" and stage == order[1]):
            raise ValueError("bad state")
        if tick >= end:
            continue
        if stage in rows:
            return "conflict", None
        rows[stage] = (tick,state)
    ticks = [rows[s][0] for s in order if s in rows]
    if any(a >= b for a,b in zip(ticks,ticks[1:])):
        return "conflict", None
    if order[1] in rows and rows[order[1]][1] == "refused" and any(s in rows for s in order[2:]):
        return "conflict", None
    for stage in order:
        if stage not in rows:
            return "unknown:" + stage, None
        if rows[stage][1] == "refused":
            return "refused:" + stage, None
    return "adopted", rows[order[-1]][0] - rows[order[0]][0]

if __name__ == "__main__":
    d = load()
    for n, way in d["attempts"].items():
        print(n, way, *audit(d,d["key"],n,12))
    print("real_network_measurement=NOT_RUN")
