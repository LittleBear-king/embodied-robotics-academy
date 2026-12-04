import json
from pathlib import Path

KEYS = {"version","round","id","verb","unit","amount"}


def contract_result(c, r):
    if set(r) != KEYS:
        return "shape", None
    for key, good in [
        ("version", r["version"] == c["version"]),
        ("round", type(r["round"]) is int and r["round"] == c["round"]),
        ("id", type(r["id"]) is str and bool(r["id"])),
        ("verb", r["verb"] == c["verb"]),
        ("unit", r["unit"] == c["unit"]),
        ("amount", type(r["amount"]) is int and 0 <= r["amount"] <= c["maximum"]),
    ]:
        if not good:
            return key, None
    return "paper-accepted", {"round":r["round"],"id":r["id"],"kind":"receipt","count":r["amount"]}


def replay(c, tokens):
    state, fields = "await-head", {}
    for action, *part in tokens:
        if state in ("pending-commit", "empty"):
            return "trailing", None
        if action == "eof":
            if state == "collect":
                return "truncated", None
            state = "empty"
        elif state == "await-head":
            if action != "head":
                return "expected-head", None
            state = "collect"
        elif action == "field":
            key, value = part
            if key not in KEYS:
                return "shape", None
            if key in fields:
                return "duplicate-field", None
            fields[key] = value
        elif action == "end":
            state = "pending-commit"
        else:
            return "unexpected", None
    if state == "pending-commit":
        return contract_result(c, fields)
    return state, None


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for name, tail in d["modes"].items():
        result, receipt = replay(d["contract"], d["parts"] + tail)
        print(f"{name}: {result}; field-count={len(d['parts'])-1}; receipt={receipt}")
