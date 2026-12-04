"""Paper sequence validation for two scalar fields; no real ordering or memory."""
import json
from pathlib import Path


def assess(row):
    if set(row) != {"id", "steps"}:
        raise ValueError("fields")
    if type(row["id"]) is not str or not row["id"] or type(row["steps"]) is not list:
        raise ValueError("contract")
    sequence = 0
    values = {"X": 0, "Y": 0}
    written = set()
    opened = None
    scratch = {}
    accepted, discarded, outcomes = [], [], []
    for step in row["steps"]:
        if step == "WB":
            if sequence % 2:
                result = "writer_busy"
            else:
                sequence += 1
                written.clear()
                result = "writer_started"
        elif step in ("WX", "WY"):
            field = step[-1]
            if not sequence % 2 or field in written:
                result = "writer_not_ready"
            else:
                values[field] = (sequence + 1) // 2
                written.add(field)
                result = "field_written"
        elif step == "WE":
            if not sequence % 2 or written != set(values):
                result = "writer_not_ready"
            else:
                sequence += 1
                result = "writer_done"
        elif step == "RS":
            if opened is not None:
                result = "reader_busy"
            elif sequence % 2:
                result = "odd_defer"
            else:
                opened, scratch = sequence, {}
                result = "reader_started"
        elif step in ("RX", "RY"):
            field = step[-1]
            if opened is None or field in scratch:
                result = "reader_not_ready"
            else:
                scratch[field] = values[field]
                result = "field_read"
        elif step == "RE":
            if opened is None or scratch.keys() != values.keys():
                result = "reader_not_ready"
            else:
                pair = [scratch["X"], scratch["Y"]]
                if opened == sequence and not sequence % 2:
                    accepted.append(pair)
                    result = "accepted"
                else:
                    discarded.append(pair)
                    result = "retry"
                opened = None
        else:
            raise ValueError("unknown step")
        outcomes.append(result)
    return dict(accepted=accepted, discarded=discarded, sequence=sequence, outcomes=outcomes)


def audit(rows):
    result = {}
    for row in rows:
        out = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate id")
        result[row["id"]] = out
    return result


if __name__ == "__main__":
    path = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(path.read_text(encoding="utf-8"))), sort_keys=True))
