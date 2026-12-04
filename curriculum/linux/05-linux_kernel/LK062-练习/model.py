"""Finite paper model: no concurrency, machine atomics, devices, or external inputs."""
import json
from pathlib import Path


def assess(row):
    if set(row) != {"id", "actors", "initial", "policy", "turns"}:
        raise ValueError("fields")
    actors, value, mode, turns = (row[k] for k in ("actors", "initial", "policy", "turns"))
    if type(row["id"]) is not str or not row["id"]:
        raise ValueError("id")
    if (type(actors) is not list or not actors or
            any(type(x) is not str or len(x) != 1 for x in actors) or
            len(set(actors)) != len(actors)):
        raise ValueError("actors")
    if type(value) is not int or value < 0 or mode not in ("plain", "fetch", "cas"):
        raise ValueError("contract")
    if type(turns) is not str or set(turns) - set(actors):
        raise ValueError("turns")
    old = {}
    done = set()
    outcomes = []
    rejected = 0
    for actor in turns:
        if actor in done:
            raise ValueError("already completed")
        if mode == "fetch":
            value += 1
            done.add(actor)
            outcomes.append("commit")
        elif actor not in old:
            old[actor] = value
            outcomes.append("load")
        else:
            seen = old.pop(actor)
            if mode == "cas" and seen != value:
                rejected += 1
                outcomes.append("reject")
            else:
                value = seen + 1
                done.add(actor)
                outcomes.append("commit")
    return dict(value=value, complete=len(done) == len(actors), done=sorted(done),
                rejected=rejected, outcomes=outcomes)


def audit(rows):
    result = {}
    for row in rows:
        out = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate id")
        result[row["id"]] = out
    return result


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
