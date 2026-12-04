from hashlib import sha256
from pathlib import Path
import json


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def review(receipt, row):
    pairs = (
        ("release", receipt["release"], row.get("release")),
        ("build", receipt["build"], row.get("build")),
        ("body", digest(receipt["body"]), None if row.get("body") is None else digest(row["body"])),
        ("debug-build", receipt["build"], row.get("debug_build")),
        ("debug-bytes", digest(receipt["debug"]), None if row.get("debug") is None else digest(row["debug"])),
    )
    for gate, expected, observed in pairs:
        if observed is None:
            return "missing-" + gate
        if observed != expected:
            return "wrong-" + gate
    rows = [item for item in row.get("symbols", []) if item[0] == receipt["symbol"]]
    if not rows:
        return "missing-symbol"
    if len(rows) != 1:
        return "ambiguous-symbol"
    if type(rows[0][1]) is not int or rows[0][1] != receipt["offset"]:
        return "wrong-offset"
    return "paper-pair"


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    for mode, row in data["modes"].items():
        print(f"{mode}: {review(data['receipt'], row)}; symbol-claim={row['symbols'][0]}")
