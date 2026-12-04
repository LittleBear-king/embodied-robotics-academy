import json
from pathlib import Path


def decide(c, row):
    keys = {"version", "round", "id", "verb", "unit", "amount"}
    if set(row) != keys:
        return "shape", None
    if row["version"] != c["version"]:
        return "version", None
    if type(row["round"]) is not int or row["round"] != c["round"]:
        return "round", None
    if type(row["id"]) is not str or not row["id"]:
        return "id", None
    if row["verb"] != c["verb"]:
        return "verb", None
    if row["unit"] != c["unit"]:
        return "unit", None
    if type(row["amount"]) is not int or not 0 <= row["amount"] <= c["maximum"]:
        return "amount", None
    return "paper-accepted", {"round":row["round"], "id":row["id"], "kind":"receipt", "count":row["amount"]}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    for mode, delta in data["modes"].items():
        row = dict(data["baseline"], **delta)
        state, receipt = decide(data["contract"], row)
        print(f"{mode}: {state}; verb={row['verb']} unit={row['unit']} amount={row['amount']} receipt={receipt}")
