import json
from pathlib import Path

STEPS = {
    ("new", "create-ok"): "created",
    ("created", "start-ok"): "running",
    ("created", "start-fail"): "start-failed",
    ("running", "stop-request"): "stopping",
    ("stopping", "stop-ok"): "stopped",
    ("start-failed", "undo-view"): "view-cleared",
    ("stopped", "undo-view"): "view-cleared",
    ("view-cleared", "undo-ticket"): "ticket-cleared",
    ("ticket-cleared", "delete-ok"): "closed",
}
CODES = {"create-ok": 0, "start-ok": 0, "start-fail": 17,
         "stop-request": 0, "stop-ok": 0, "delete-ok": 0}


def replay(generation, count, events):
    by_seq = {}
    for event in events:
        seq, gen, kind, rc, obj = event
        if (type(seq) is not int or not 1 <= seq <= count or
                type(gen) is not int or gen != generation):
            return {"status": "REJECT", "reason": "identity"}
        if seq in by_seq:
            return {"status": "REJECT", "reason": "duplicate"}
        by_seq[seq] = (kind, rc, obj)
    stage = "new"
    history = [stage]
    pending, receipts, codes = [], [], []
    for seq in range(1, count + 1):
        if seq not in by_seq:
            status, reason = "UNKNOWN", "gap"
            break
        kind, rc, obj = by_seq[seq]
        next_stage = STEPS.get((stage, kind))
        if next_stage is None:
            status, reason = "REJECT", "transition"
            break
        if kind.startswith("undo-"):
            expected = kind[5:]
            if type(rc) is not int or rc != 0 or obj != [expected, generation]:
                status, reason = "REJECT", "receipt"
                break
            pending.remove(expected)
            receipts.append([seq, expected, generation])
        else:
            if type(rc) is not int or CODES[kind] != rc or obj is not None:
                status, reason = "REJECT", "operation-code"
                break
            codes.append([seq, kind, rc])
            if kind == "create-ok":
                pending = ["ticket", "view"]
        stage = next_stage
        history.append(stage)
    else:
        status, reason = ("VERIFIED", "closed") if stage == "closed" else ("UNKNOWN", "open")
    return {"status": status, "reason": reason, "history": history,
            "pending": pending, "receipts": receipts, "codes": codes,
            "retained": ["shared-catalog"]}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def samples():
    raw = load()
    for case in raw["cases"]:
        rows = {e[0]: e[:] for e in raw[case["base"]]}
        for seq, edits in case.get("change", {}).items():
            for col, value in edits:
                rows[int(seq)][col] = value
        for seq in case.get("omit", []):
            del rows[seq]
        order = case.get("order", list(rows))
        yield case, [rows[s] for s in order]


if __name__ == "__main__":
    for c, rows in samples():
        print(c["name"], json.dumps(replay(8, c["count"], rows), ensure_ascii=False))
