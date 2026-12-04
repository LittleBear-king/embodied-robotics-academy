import json
from pathlib import Path


def inspect(parent, fork, first):
    if parent["round"] != 4:
        return "scope", None
    if set(first) != {"parent","child"}:
        return "missing", None
    if any(x < fork for x in first.values()):
        return "time", None
    if parent["policy"] not in ("NORMAL","FIFO","RR") or not parent["affinity"]:
        return "unsupported", None
    reset = parent["reset_on_fork"]
    child_policy = "NORMAL" if reset and parent["policy"] in ("FIFO","RR") else parent["policy"]
    child_nice = max(0,parent["nice"]) if reset else parent["nice"]
    return "known", {
        "child": {"policy":child_policy,"nice":child_nice,"affinity":list(parent["affinity"]),"spent":0,"reset_on_fork":False},
        "parent_spent_at_snapshot":parent["spent"],
        "first": dict(first), "child_ready_interval": [fork,first["child"]],
    }


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    data = load()
    for name, reset in data["modes"].items():
        print(f"{name}: {inspect(dict(data['parent'],reset_on_fork=reset),data['fork'],data['first'])}")
