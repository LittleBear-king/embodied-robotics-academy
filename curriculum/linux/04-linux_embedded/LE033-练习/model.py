"""Synthetic positive dependency graph only. No access to boot or hardware."""
import json
from pathlib import Path

LOC = ("builtin", "early", "root", "none")
FW = ("embedded", "early", "root", "none")
FLAGS = ("archive", "loader", "admit", "board", "medium", "target")
NODES = ("K", "A", "L", "W", "Hc", "H", "Fc", "F", "R")


def closure(row, fill):
    if (set(row) != {"host", "fs", "firmware", *FLAGS}
            or row["host"] not in LOC or row["fs"] not in LOC or row["firmware"] not in FW
            or any(row[k] is not None and type(row[k]) is not bool for k in FLAGS)):
        raise ValueError("invalid paper input")
    roots = {"K", *(k for k in FLAGS if row[k] is True or (row[k] is None and fill))}
    rules = dict(A=("K", "archive"), L=("A", "loader"), H=("Hc", "W", "board"),
                 F=("Fc",), R=("H", "F", "medium", "target"))
    code_route = {"builtin": ("K",), "early": ("L", "admit"), "root": ("R", "admit")}
    file_route = {"embedded": ("K",), "early": ("A",), "root": ("R",)}
    for node, mode, options in (("Hc", row["host"], code_route),
                                ("Fc", row["fs"], code_route),
                                ("W", row["firmware"], file_route)):
        if mode in options:
            rules[node] = options[mode]
    attained = dict(K=0)
    epoch = 0
    while True:
        ready = {node for node, prerequisites in rules.items()
                 if node not in roots and set(prerequisites) <= roots}
        if not ready:
            return dict(round=attained, missing={
                node: sorted(set(rules[node]) - roots) if node in rules else ["no-route"]
                for node in NODES if node not in roots})
        epoch += 1
        attained.update({node: epoch for node in sorted(ready)})
        roots.update(ready)


def assess(row):
    low, high = closure(row, False), closure(row, True)
    kind = "reachable" if "R" in low["round"] else "unproven" if "R" in high["round"] else "blocked"
    return dict(result=kind, confirmed=low, optimistic=high)


def main():
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        out = assess({**packet["base"], **case["change"]})
        print(json.dumps(dict(name=case["name"], **out), sort_keys=True))


if __name__ == "__main__":
    main()
