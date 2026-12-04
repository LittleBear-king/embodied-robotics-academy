"""A small paper model of retry evidence, not the kernel's driver core."""
import json
from pathlib import Path


def assess(row):
    if type(row) is not dict or set(row) != {"id", "config_ok", "events"}:
        raise ValueError("fields")
    if (type(row["id"]) is not str or not row["id"] or type(row["config_ok"]) is not bool
            or type(row["events"]) is not list or any(type(x) is not str for x in row["events"])):
        raise ValueError("contract")
    stage, ready, held = "idle", False, []
    attempts = 0
    history = []
    for event in row["events"]:
        released = []
        if event in ("probe", "run"):
            eligible = stage == ("idle" if event == "probe" else "queued")
            if not eligible:
                outcome = "not_eligible"
            else:
                attempts += 1
                if not row["config_ok"]:
                    stage, outcome = "failed", "invalid_configuration"
                elif not ready:
                    # Partial paper ticket is returned in this abstract attempt.
                    released = ["temporary"]
                    stage, outcome = "deferred", "missing_supplier"
                else:
                    held = ["supplier", "temporary"]
                    stage, outcome = "bound", "bound"
        elif event in ("ready-main", "gone-main"):
            ready = event == "ready-main"
            outcome = "supplier_ready" if ready else "supplier_gone"
        elif event == "hint-main":
            if stage == "queued":
                outcome = "coalesced"
            elif stage == "deferred" and ready:
                stage, outcome = "queued", "retry_queued"
            else:
                outcome = "ignored_hint"
        elif event == "hint-aux":
            outcome = "ignored_hint"
        elif event == "withdraw":
            if stage in ("bound", "withdrawn"):
                outcome = "not_eligible"
            else:
                stage, outcome = "withdrawn", "withdrawn"
        else:
            raise ValueError("unknown event")
        history.append(dict(outcome=outcome, stage=stage, returned=released, held=held[:]))
    return dict(stage=stage, attempts=attempts, held=held, ready=ready, history=history)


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
