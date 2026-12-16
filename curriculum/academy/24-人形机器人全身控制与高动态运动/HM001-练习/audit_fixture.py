"""Offline manifest and paper-JSON baseline audit; no engine or executable model."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = ("paper-model.json", "paper-case.json")
PINS = (
    "280806ec8ea64e8c29c467451383136acf0578a51f04c1b259202cb679746499",
    "14289030e5af9f19d3359c12119c4aa306507aa6c00991b1bcbacf14417b3e96",
)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def shape(raw):
    return (raw[0] == {"kind": "paper-fixture", "nodes": ["root", "label"], "schema": 1}
            and type(raw[0].get("schema")) is int
            and raw[1] == {"scene": "index-card", "steps": 3}
            and type(raw[1].get("steps")) is int)


def classify(blobs, run_claim):
    parsed = tuple(json.loads(blob.decode("utf-8")) for blob in blobs)
    fixture_match = shape(parsed)
    byte_match = tuple(map(digest, blobs)) == PINS
    if run_claim:
        return byte_match, fixture_match, "run_claim_not_supported"
    if not byte_match:
        return byte_match, fixture_match, "quarantine_drift"
    if not fixture_match:
        return byte_match, fixture_match, "fixture_mismatch"
    return byte_match, fixture_match, "baseline_bytes_only"


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    blobs = tuple((ROOT / name).read_bytes() for name in FILES)
    variants = (
        ("baseline", blobs, False, (True, True, "baseline_bytes_only")),
        ("whitespace", (blobs[0] + b"\n", blobs[1]), False, (False, True, "quarantine_drift")),
        ("changed_field", (blobs[0], b'{"scene":"index-card","steps":4}\n'), False,
         (False, False, "quarantine_drift")),
        ("run_claim", blobs, True, (True, True, "run_claim_not_supported")),
    )
    for label, raw, claim, expected in variants:
        actual = classify(raw, claim)
        require(actual == expected, label)
        print(f"{label}: bytes={str(actual[0]).lower()} schema_example={str(actual[1]).lower()}"
              f" verdict={actual[2]} engine=not_run")
    for name, blob in zip(FILES, blobs, strict=True):
        print(f"file={name} length={len(blob)} sha256={digest(blob)}")


if __name__ == "__main__":
    main()
