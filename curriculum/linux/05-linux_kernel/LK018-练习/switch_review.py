import json
from pathlib import Path

STAGES = ("select", "prepare", "switch", "observe-root", "observe-service")

def review(case):
    result = []
    prior = -1
    for stage in STAGES:
        rows = [r for r in case["rows"] if r["run"] == case["run"] and r["stage"] == stage]
        if len(rows) != 1:
            return result, stage, "missing" if not rows else "ambiguous"
        r = rows[0]
        if r["seq"] <= prior:
            return result, stage, "out-of-order"
        if r["status"] != "ok":
            return result, stage, "reported-failure"
        if r["root"] != case["root"] or r["view"] != case["view"]:
            return result, stage, "identity-mismatch"
        result.append(stage)
        prior = r["seq"]
    return result, "-", "witnessed"

def cases():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in cases().items():
        verified, stage, status = review(case)
        print(name, len(verified), stage, status)
