"""Offline audit of a literal toy lineage manifest. No data capture or modeling."""
from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path

# id, scope, verified root episode, canonical teaching-symbol payload
BASE = (
    ("a0", "raw", "epA", "A/raw"),
    ("a1", "train", "epA", "A/1"),
    ("b0", "raw", "epB", "B/raw"),
    ("b1", "test", "epB", "B/1"),
)
EDGES = (("a0", "a1"), ("b0", "b1"))
CASES = {
    "clean": (BASE, EDGES, ("a1",)),
    "siblings": (
        BASE[:-1] + (("b1", "test", "epA", "B/1"),), (("a0", "a1"), ("a0", "b1")), ("a1",)),
    "transitive": (
        BASE + (("mid", "artifact", None, None),), EDGES + (("a1", "mid"), ("mid", "b1")), ("a1",)),
    "canonical_copy": (
        BASE[:-1] + (("b1", "test", "epB", "A/1"),), EDGES, ("a1",)),
    "shared_fit": (BASE, EDGES, ("a1", "b1")),
    "unknown_root": (
        BASE[:-1] + (("b1", "test", None, "B/1"),), (("a0", "a1"),), ("a1",)),
    "known_failure_and_gap": (
        BASE[:-1] + (("b1", "test", None, "A/1"),), (("a0", "a1"),), ("a1",)),
    "chain_of_groups": (
        BASE + (("a2", "train", "epA", "B/1"),),
        EDGES + (("a0", "a2"),), ("a1", "a2")),
    "unknown_fit_input": (BASE, EDGES, ("a1", "unresolved")),
}

def witness_case(rows, edges, fit):
    ids = [r[0] for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate manifest identity")
    roles = {row[0]: row[1] for row in rows}
    graph = defaultdict(set)
    groups = defaultdict(list)
    payloads = defaultdict(list)
    join = defaultdict(set)
    for a, b in edges:
        if a not in roles or b not in roles:
            raise ValueError("unknown edge endpoint")
        graph[b].add(a)

    def ancestors(r):
        pending, seen = list(graph[r]), set()
        while pending:
            cur = pending.pop()
            if cur == r:
                raise ValueError("lineage cycle")
            if cur not in seen:
                seen.add(cur)
                pending.extend(graph[cur])
        return seen

    traces = {i: ancestors(i) for i in ids}
    for a, b in edges:
        join[a].add(b)
        join[b].add(a)
    targets, gaps, notes = [], [], []
    for i, role, root, payload in rows:
        if root is not None:
            groups[root].append(i)
        if payload is not None:
            payloads[payload].append(i)
        if role not in ("train", "test"):
            continue
        targets.append(i)
        if root is None:
            gaps.append("root:" + i)
        if payload is None:
            gaps.append("payload:" + i)
    for kind, gr in (("episode", groups), ("payload", payloads)):
        for members in gr.values():
            for a, b in combinations(sorted(members), 2):
                join[a].add(b)
                join[b].add(a)
                if {roles[a], roles[b]} == {"train", "test"}:
                    notes.append(f"{kind}:{a}:{b}")
    for a, b in combinations(sorted(targets), 2):
        if {roles[a], roles[b]} != {"train", "test"}:
            continue
        if a in traces[b] or b in traces[a]:
            notes.append(f"ancestor:{a}:{b}")
        for root in sorted(traces[a] & traces[b]):
            notes.append(f"common_source:{a}:{b}:{root}")
    for i in fit:
        if i not in roles:
            gaps.append("fit_input:" + i)
        elif roles[i] == "test":
            notes.append("learned_statistic:" + i)
        else:
            for t in sorted(traces[i]):
                if roles[t] == "test":
                    notes.append(f"learned_statistic_indirect:{i}:{t}")
    components, seen = [], set()
    for i in sorted(ids):
        if i in seen:
            continue
        stack, component = [i], set()
        while stack:
            k = stack.pop()
            if k not in component:
                component.add(k)
                stack.extend(join[k])
        seen.update(component)
        used = sorted(component.intersection(targets))
        if len({roles[k] for k in used}) == 2:
            components.append(used)
    verdict = "fail" if notes or components else "unknown" if gaps else "pass_on_manifest"
    return {"verdict": verdict, "crossing_components": components,
            "local_witnesses": sorted(notes), "gaps": sorted(gaps)}

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir", type=Path, required=True)
    args = parser.parse_args()
    report = {"scope": "synthetic-only", "claim": "held-out-episode",
              "cards": {k: witness_case(*v) for k, v in CASES.items()}}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
