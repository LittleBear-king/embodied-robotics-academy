import json
from pathlib import Path


def assess(contract, evidence):
    checks = (
        ("control", evidence.get("control_truncated"), False),
        ("count", evidence.get("attachments"), 1),
        ("purpose", evidence.get("operation"), contract["operation"]),
        ("object", evidence.get("object"), contract["object"]),
        ("generation", evidence.get("generation"), contract["generation"]),
        ("containment", evidence.get("closed_on_exec"), True),
        ("ownership", evidence.get("owned"), True),
    )
    right = evidence.get("rights")
    failures = []
    missing = []
    for key, current, required in checks:
        if current is None:
            missing.append(key)
        elif type(current) is not type(required) or current != required:
            failures.append(key)
    if right is None:
        missing.append("rights")
    elif len(right) != len(contract["rights"]) or set(right) != set(contract["rights"]):
        failures.append("rights")
    status = "reject" if failures else ("hold" if missing else "paper-adopt")
    return status, failures, missing


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    for mode, delta in data["modes"].items():
        row = dict(data["baseline"], **delta)
        status, failed, missing = assess(data["contract"], row)
        print(f"{mode}: {status}; slot={row['fd']} failed={failed} missing={missing}")
