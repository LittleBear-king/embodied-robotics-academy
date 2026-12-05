import json
from pathlib import Path


def bounded(v):
    return type(v) is int and 0 <= v <= 100


def closed(v):
    return type(v) is list and len(v) == 2 and all(bounded(t) for t in v) and v[0] <= v[1]


def compare(view, card):
    if (type(view) is not dict or type(card) is not dict
            or set(view) != {"session","seq","value","clock","now","max_age"}
            or set(card) != {"session","seq","value","clock","sample","received"}):
        raise ValueError("record schema")
    for record in (view,card):
        if (record["session"] not in ("A","B") or not bounded(record["seq"])
                or record["value"] not in ("P","Q") or record["clock"] not in ("C","D")):
            raise ValueError("header schema")
    if (not closed(view["now"]) or not bounded(view["max_age"]) or not bounded(card["received"])
            or (card["sample"] is not None and not closed(card["sample"]))):
        raise ValueError("time schema")
    if card["session"] != view["session"]:
        order = "other-session"
    elif card["seq"] > view["seq"]:
        order = "higher-sequence"
    elif card["seq"] < view["seq"]:
        order = "lower-sequence"
    else:
        order = "same-key" if card["value"] == view["value"] else "key-conflict"
    ages = None
    if card["clock"] != view["clock"]:
        freshness = "clock-unmapped"
    elif card["sample"] is None:
        freshness = "sample-time-missing"
    else:
        lo = view["now"][0]-card["sample"][1]
        hi = view["now"][1]-card["sample"][0]
        ages = [lo,hi]
        h = view["max_age"]
        freshness = ("future" if hi<0 else "stale" if lo>h else
                     "fresh" if 0<=lo and hi<=h else "ambiguous")
    return {"order":order,"freshness":freshness,"age_range":ages,
            "paper_candidate":order=="higher-sequence" and freshness=="fresh",
            "permits_real_action":False}


if __name__ == "__main__":
    raw = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([compare(raw["view"],s) for s in raw["samples"]],sort_keys=True,indent=2))
