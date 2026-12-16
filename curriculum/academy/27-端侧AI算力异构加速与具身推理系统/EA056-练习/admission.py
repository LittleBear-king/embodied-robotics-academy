"""Offline contract comparison with fixed inert example bytes; no model opens."""
import hashlib
import json

PAYLOAD = b"demo"
# Independent fixture witness: supplied expected digest, not calculated while building manifest.
EXPECTED = "2a97516c354b68848cdbd8f54a226a0a55b21ed138e207ad6c5cbb9c00aa5aea"
MANIFEST = """
{"schema":1,"payload_sha256":"%s",
"inputs":[{"id":"a","unit":"toy-distance","frame":"local"},
          {"id":"b","unit":"toy-rate","frame":"local"}]}
""" % EXPECTED
POLICY = (("a", "toy-distance", "local"), ("b", "toy-rate", "local"))


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate-key")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("non-finite-token")


def admission(payload, manifest_text):
    try:
        info = json.loads(manifest_text, object_pairs_hook=unique_object,
                          parse_constant=reject_constant)
    except (ValueError, RecursionError):
        return "invalid-json"
    if (type(info) is not dict or set(info) != {"schema", "payload_sha256", "inputs"}
            or type(info["schema"]) is not int or info["schema"] != 1
            or type(info["payload_sha256"]) is not str
            or type(info["inputs"]) is not list):
        return "invalid-schema"
    fields = []
    for record in info["inputs"]:
        if (type(record) is not dict or set(record) != {"id", "unit", "frame"}
                or any(type(record[key]) is not str for key in record)):
            return "invalid-input"
        fields.append((record["id"], record["unit"], record["frame"]))
    if len({field[0] for field in fields}) != len(fields):
        return "duplicate-input"
    if hashlib.sha256(payload).hexdigest() != info["payload_sha256"]:
        return "payload-mismatch"
    if tuple(fields) != POLICY:
        return "contract-mismatch"
    return "admission-only"


def main():
    data = json.loads(MANIFEST)
    reversed_fields = dict(data, inputs=list(reversed(data["inputs"])))
    cases = (
        ("original", PAYLOAD, MANIFEST, "admission-only"),
        ("manifest whitespace", PAYLOAD, json.dumps(data), "admission-only"),
        ("altered payload", b"Demo", MANIFEST, "payload-mismatch"),
        ("reversed order", PAYLOAD, json.dumps(reversed_fields), "contract-mismatch"),
        ("different unit", PAYLOAD, MANIFEST.replace("toy-rate", "toy-distance"), "contract-mismatch"),
        ("different frame", PAYLOAD, MANIFEST.replace("local", "world", 1), "contract-mismatch"),
        ("duplicate input", PAYLOAD, MANIFEST.replace('"id":"b"', '"id":"a"'), "duplicate-input"),
        ("duplicate key", PAYLOAD, MANIFEST.replace('"schema":1', '"schema":1,"schema":1'), "invalid-json"),
        ("boolean version", PAYLOAD, MANIFEST.replace('"schema":1', '"schema":true'), "invalid-schema"),
        ("nonfinite token", PAYLOAD, MANIFEST.replace('"schema":1', '"schema":NaN'), "invalid-json"),
    )
    need(len(cases) == 10, "fixture count")
    for label, payload, manifest, expected in cases:
        result = admission(payload, manifest)
        need(result == expected, f"{label}: got {result}, expected {expected}")
        print(f"{label}: {result}")
    print("inert bytes only; no model load, no artifact signature, no publication")


if __name__ == "__main__":
    main()
