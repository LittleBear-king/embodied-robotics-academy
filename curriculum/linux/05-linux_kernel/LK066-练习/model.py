"""Paper cutoff/grace/reclaim model; never creates RCU objects or accesses memory."""
import json
from pathlib import Path


def assess(row):
    if set(row) != {"id", "events"}:
        raise ValueError("fields")
    if type(row["id"]) is not str or not row["id"] or type(row["events"]) is not list:
        raise ValueError("contract")
    stage = "published"
    readers = {}
    cached = set()
    required = set()
    history = []
    for event in row["events"]:
        if type(event) is not list or len(event) != 2:
            raise ValueError("event")
        op, person = event
        if op in ("enter", "exit", "lookup", "use"):
            if type(person) is not str or not person:
                raise ValueError("reader")
        elif op in ("unlink", "start", "reclaim"):
            if person is not None:
                raise ValueError("writer")
        else:
            raise ValueError("action")
        if op == "enter":
            readers[person] = readers.get(person, 0) + 1
            answer = "entered"
        elif op == "exit":
            if person not in readers:
                answer = "no_window"
            else:
                readers[person] -= 1
                if readers[person] == 0:
                    del readers[person]
                    cached.discard(person)
                    required.discard(person)
                answer = "exited"
        elif op == "lookup":
            if person not in readers:
                answer = "no_window"
            elif stage == "published":
                cached.add(person)
                answer = "old"
            else:
                answer = "absent"
        elif op == "use":
            answer = "usable" if person in cached and person in readers else "no_old_claim"
        elif op == "unlink":
            if stage == "published":
                stage = "unlinked"
                answer = "unlinked"
            else:
                answer = "already_unlinked"
        elif op == "start":
            if stage == "unlinked":
                stage = "waiting"
                required = set(readers)
                answer = "started"
            else:
                answer = "wrong_stage"
        elif stage != "waiting":
            answer = "wrong_stage"
        elif required:
            answer = "wait_readers"
        else:
            stage = "retired"
            answer = "reclaimed"
        history.append(dict(outcome=answer, stage=stage, required=sorted(required),
                            active=sorted(readers)))
    return dict(stage=stage, history=history)


def audit(rows):
    result = {}
    for row in rows:
        v = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate case")
        result[row["id"]] = v
    return result


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
