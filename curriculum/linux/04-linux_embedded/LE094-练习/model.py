import json
from pathlib import Path

EDGES = {
    ("start","open"):"opened", ("opened","sample"):"opened", ("opened","close"):"closed"
}


def unique_objects(pairs):
    row = {}
    for k,v in pairs:
        if k in row:
            raise ValueError("duplicate field")
        row[k] = v
    return row


def replay(rows):
    if type(rows) is not list:
        raise ValueError("history schema")
    for row in rows:
        if type(row) is not dict or set(row) != {"seq","event"}:
            raise ValueError("row schema")
        seq, event = row["seq"], row["event"]
        if type(seq) is not int or not 0 <= seq <= 99 or event not in ("open","sample","close"):
            raise ValueError("field schema")
    state = "start"
    accepted, samples, duplicates = 0, 0, 0
    prior = None
    issue = None
    for index, row in enumerate(rows):
        seq, event = row["seq"], row["event"]
        if prior == (seq,event):
            duplicates += 1
            continue
        if seq != accepted:
            issue = [index, "gap" if seq > accepted else "sequence-conflict"]
            break
        if (state,event) not in EDGES:
            issue = [index,"transition"]
            break
        state = EDGES[state,event]
        prior = (seq,event)
        accepted += 1
        samples += int(event == "sample")
    status = ("stopped" if issue is not None else
              {"start":"empty","opened":"prefix","closed":"complete"}[state])
    return {"status":status,"accepted":accepted,"samples":samples,"duplicates":duplicates,
            "issue":issue,"permits_real_action":False}


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"),
                      object_pairs_hook=unique_objects)
    print(json.dumps([replay(case) for case in rows], sort_keys=True, indent=2))
