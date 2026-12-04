import hashlib
import json
from pathlib import Path

EVENTS = (
    ("loader", "handoff-kernel"),
    ("kernel", "initialized"),
    ("early", "entry-observed"),
    ("early", "target-ready"),
    ("receiver", "root-observed"),
    ("service", "ready"),
)

def identity(plan):
    raw = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(raw).hexdigest()

def compare(plan, capture):
    if capture["plan_id"] != identity(plan):
        return 0, "plan-mismatch"
    if capture["run"] != plan["run"]:
        return 0, "run-mismatch"
    rows = capture["events"]
    seq = [r[0] for r in rows]
    if seq != sorted(set(seq)):
        return 0, "sequence-error"
    for i, (source, stage) in enumerate(EVENTS):
        if i >= len(rows):
            return i, "missing:" + stage
        _, got_source, got_stage, result = rows[i]
        if got_stage != stage:
            return i, "expected:" + stage
        if got_source != source:
            return i, "wrong-source:" + stage
        if result != "ok":
            return i, "reported-failure:" + stage
    if len(rows) != len(EVENTS):
        return len(EVENTS), "unexpected-tail"
    if capture["end"] != "complete":
        return len(EVENTS), "capture-incomplete"
    return len(EVENTS), "synthetic-chain-witnessed"

def fixtures():
    return json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, item in fixtures().items():
        print(name, *compare(item["plan"], item["capture"]))
