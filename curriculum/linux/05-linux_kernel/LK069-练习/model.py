"""Paper lock order review. No actual locks/tasks, addresses, or kernel activity."""
import json
from pathlib import Path


def cycle(adj):
    active = []
    finished = set()

    def find(node):
        if node in active:
            return active[active.index(node):] + [node]
        if node in finished:
            return None
        active.append(node)
        for neighbor in sorted(adj[node]):
            hit = find(neighbor)
            if hit is not None:
                return hit
        active.pop()
        finished.add(node)
        return None

    for node in sorted(adj):
        hit = find(node)
        if hit is not None:
            return hit
    return None


def assess(row):
    if type(row) is not dict or set(row) != {"id", "paths"}:
        raise ValueError("fields")
    if (type(row["id"]) is not str or not row["id"] or
            type(row["paths"]) is not list or not row["paths"]):
        raise ValueError("contract")
    nodes, path_names = set(), set()
    provenance = {}
    for path in row["paths"]:
        if type(path) is not dict or set(path) != {"id", "steps"} or type(path["steps"]) is not list:
            raise ValueError("path fields")
        name = path["id"]
        if type(name) is not str or not name or name in path_names:
            raise ValueError("path identity")
        path_names.add(name)
        held = set()
        for n, step in enumerate(path["steps"], 1):
            if type(step) is not list or len(step) != 2:
                raise ValueError("step shape")
            op, lock = step
            if op not in ("+", "-") or type(lock) is not str or not lock:
                raise ValueError("step value")
            nodes.add(lock)
            if op == "+":
                if lock in held:
                    raise ValueError("reentrant acquisition")
                for source in held:
                    provenance.setdefault((source, lock), []).append([name, n])
                held.add(lock)
            else:
                if lock not in held:
                    raise ValueError("unowned release")
                held.remove(lock)
        if held:
            raise ValueError("unfinished ownership")
    graph = {n: set() for n in nodes}
    for a, b in provenance:
        graph[a].add(b)
    witness = cycle(graph)
    evidence = [[a, b, sorted(provenance[a, b])] for a, b in sorted(provenance)]
    return dict(status="cycle_candidate" if witness else "no_cycle_in_input",
                witness=witness, evidence=evidence)


def audit(rows):
    result = {}
    for row in rows:
        out = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate case")
        result[row["id"]] = out
    return result


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))), sort_keys=True))
