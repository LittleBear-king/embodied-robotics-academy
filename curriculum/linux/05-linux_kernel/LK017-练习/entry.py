import json
from pathlib import Path

def classify(case):
    identity = (case["run"], case["image"])
    rows = [r for r in case["events"] if tuple(r[:2]) == identity]
    seq = [r[2] for r in rows]
    if seq != sorted(set(seq)):
        return "INVALID_ORDER"
    required = ["unpack-ok", "check-present", "exec-ok", "early-ready", "handoff-ok", "service-ready"]
    negatives = {
        (0, "unpack-failed"): "UNPACK_FAILED",
        (1, "check-missing"): "ENTRY_MISSING",
        (2, "exec-failed"): "EXEC_FAILED",
        (4, "handoff-failed"): "HANDOFF_FAILED",
    }
    i = 0
    for _, _, _, state in rows:
        if (i, state) in negatives:
            return negatives[i, state]
        if i == len(required) or required[i] != state:
            return "INCOMPLETE_CHAIN"
        i += 1
    return "CHAIN_WITNESSED" if i == len(required) else "INCOMPLETE_CHAIN"

def cases():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in cases().items():
        print(name, classify(case))
