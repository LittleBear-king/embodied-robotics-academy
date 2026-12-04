import json
from pathlib import Path


def submit(c, ledger, row):
    if (row.get("scope"), row.get("generation")) != (c["scope"], c["generation"]):
        return "wrong-scope", None
    if row.get("verb") != c["verb"]:
        return "wrong-verb", None
    value = row.get("value")
    if type(value) is not int or not 0 <= value <= 9:
        return "wrong-value", None
    identity = (row["scope"], row["generation"], row["key"])
    intent = (row["verb"], value)
    if identity in ledger:
        saved, result = ledger[identity]
        if saved != intent:
            return "conflict", None
        return "replayed", result.copy()
    result = {"key":row["key"], "generation":row["generation"], "value":value}
    ledger[identity] = (intent, result.copy())
    return "committed", result


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    for mode, value in data["modes"].items():
        ledger = {}
        c = data["contract"]
        first = data["first"]
        initial, _ = submit(c, ledger, first)  # Synthetic reply declared unobserved.
        retry, result = submit(c, ledger, dict(first, link=data["retry_link"], value=value))
        print(f"{mode}: first={initial} first-visible=False retry={retry} committed={len(ledger)} result={result}")
