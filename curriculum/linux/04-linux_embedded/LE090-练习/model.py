from pathlib import Path
import json

GATES = ("scope", "manifest", "content", "compatibility", "return_data")
STATES = ("match", "mismatch", "unknown")


def adjudicate(row):
    if set(row) != {"id", *GATES} or type(row["id"]) is not str or not row["id"]:
        raise ValueError("row schema")
    rejected = []
    unknown = []
    for gate in GATES:
        state = row[gate]
        if state not in STATES:
            raise ValueError("state schema")
        if state == "mismatch":
            rejected.append(gate)
        elif state == "unknown":
            unknown.append(gate)
    return {
        "id": row["id"],
        "classification": "refuse" if rejected else ("pending" if unknown else "classroom-pass"),
        "rejected": rejected,
        "unknown": unknown,
        "permits_real_action": False,
    }


def review(rows):
    if not isinstance(rows, list):
        raise ValueError("batch schema")
    results = []
    identifiers = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("row schema")
        report = adjudicate(row)
        if report["id"] in identifiers:
            raise ValueError("duplicate id")
        identifiers.add(report["id"])
        results.append(report)
    return results


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


if __name__ == "__main__":
    model_cards = Path(__file__).with_name("cases.json")
    rows = json.loads(model_cards.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    print(json.dumps(review(rows), ensure_ascii=False, sort_keys=True, indent=2))
