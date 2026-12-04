import json
from pathlib import Path


def review(contract, row):
    if row.get("subject") is None or row.get("generation") is None:
        return "hold", [], ["scope"]
    if (row["subject"], row["generation"]) != (contract["subject"], contract["generation"]):
        return "reject", ["scope"], []
    failed, missing = [], []
    if row.get("coverage") != "complete":
        missing.append("coverage")
    lookup = {}
    for phase, verb, actual, audit in row.get("rows", []):
        lookup.setdefault((phase, verb), []).append(actual)
    expected = {(phase, verb): action for phase, verb, action in contract["cells"]}
    for key, wanted in expected.items():
        label = "/".join(key)
        found = lookup.get(key, [])
        if not found or found == [None]:
            missing.append(label)
        elif len(found) != 1 or found[0] != wanted:
            failed.append(label)
    failed.extend("/".join(key) for key in sorted(lookup.keys() - expected.keys()))
    return ("reject" if failed else "hold" if missing else "paper-pass"), failed, missing


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    case = load()
    for name, patch in case["modes"].items():
        row = dict(case["baseline"], **patch)
        outcome, failed, missing = review(case["contract"], row)
        audited = sum(cell[3] for cell in row["rows"])
        print(f"{name}: {outcome} audited={audited} failed={failed} missing={missing}")
