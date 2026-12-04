"""Synthetic Kconfig subset; not a kernel configuration parser."""
import json
from pathlib import Path

LEVELS = ("n", "m", "y")
TRI = ("bus", "power", "codec")
FLAGS = ("reveal", "quiet", "fast")


def evaluate(row):
    if (set(row) != {*TRI, *FLAGS, "request"}
            or any(row[k] not in LEVELS for k in TRI)
            or any(type(row[k]) is not bool for k in FLAGS)
            or (row["request"] is not None and row["request"] not in LEVELS)):
        raise ValueError("invalid paper configuration")
    bus, power, codec = [LEVELS.index(row[k]) for k in TRI]
    ceiling = min(bus, power)
    visible = ceiling > 0 and row["reveal"]
    request = row["request"]
    if visible and request is not None:
        desire, origin = request, "visible-request"
    elif row["quiet"]:
        desire, origin = "n", "quiet-default"
    elif row["fast"]:
        desire, origin = "y", "fast-default"
    else:
        desire, origin = "m", "fallback-default"
    trial = LEVELS.index(desire)
    feature = min(trial, ceiling)
    helper = min(feature, codec)
    return dict(values={"T": LEVELS[feature], "D": LEVELS[helper]},
                ceiling=LEVELS[ceiling], visible=visible, desire=desire, origin=origin,
                clipped=trial > ceiling,
                request_ignored=request is not None and not visible)


def compare(old, new):
    return {key: [old["values"][key], new["values"][key]]
            for key in sorted(old["values"])
            if old["values"][key] != new["values"][key]}


def main():
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        old = evaluate({**packet["base"], **case["before"]})
        new = evaluate({**packet["base"], **case["after"]})
        print(json.dumps(dict(name=case["name"], old=old, new=new, diff=compare(old, new)),
                         sort_keys=True))


if __name__ == "__main__":
    main()
