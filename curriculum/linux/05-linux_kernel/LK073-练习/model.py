"""Paper ownership ledger; no real resources or OS actions."""
import json
from pathlib import Path


DEPENDENCY = {"a": None, "b": "a", "c": "b"}


def assess(row):
    if type(row) is not dict or set(row) != {"id", "events"}:
        raise ValueError("fields")
    if (type(row["id"]) is not str or not row["id"] or type(row["events"]) is not list
            or any(type(s) is not str for s in row["events"])):
        raise ValueError("identity")
    held = []
    anchor = None
    worker = note = False
    stage = "attached"
    history = []
    for step in row["events"]:
        released = []
        if step in ("get-a", "get-b", "get-c"):
            item = step[-1]
            parent = DEPENDENCY[item]
            if stage != "attached" or item in held or (parent is not None and parent not in held):
                out = "claim_denied"
            else:
                held.append(item)
                out = "recorded"
        elif step == "group":
            if stage != "attached" or anchor is not None:
                out = "wrong_stage"
            else:
                anchor, out = len(held), "group_open"
        elif step == "commit":
            if anchor is None:
                out = "no_group"
            else:
                anchor, out = None, "group_kept"
        elif step == "rollback":
            if anchor is None:
                out = "no_group"
            elif worker and "c" in held[anchor:]:
                out = "work_live"
            else:
                released = held[anchor:][::-1]
                held = held[:anchor]
                anchor, out = None, "group_returned"
        elif step == "work-start":
            if "c" not in held or worker:
                out = "work_denied"
            else:
                worker, out = True, "work_live"
        elif step == "work-stop":
            if not worker:
                out = "no_work"
            else:
                worker, out = False, "work_stopped"
        elif step == "note-open":
            if stage != "attached" or note:
                out = "note_denied"
            else:
                note, out = True, "note_open"
        elif step == "note-close":
            if not note:
                out = "no_note"
            else:
                note, out = False, "note_closed"
        elif step == "detach":
            if stage != "attached" or anchor is not None:
                out = "wrong_stage"
            elif worker:
                out = "work_live"
            else:
                released = held[::-1]
                held = []
                stage, out = "detached", "detached"
        elif step == "settle":
            if stage != "detached" or note:
                out = "not_settled"
            else:
                stage, out = "settled", "settled"
        else:
            raise ValueError("unknown step")
        history.append(dict(outcome=out, released=released, held=held[:], stage=stage, note=note))
    return dict(stage=stage, held=held, note=note, history=history)


def audit(rows):
    result = {}
    for row in rows:
        out = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate case")
        result[row["id"]] = out
    return result


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
