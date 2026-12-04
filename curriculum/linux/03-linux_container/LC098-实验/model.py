import json
from pathlib import Path


def analyze(nodes, seed, edges):
    if not isinstance(nodes, list) or not all(isinstance(n, str) and n for n in nodes):
        raise ValueError("invalid nodes")
    universe = set(nodes)
    if len(universe) != len(nodes) or seed not in universe:
        raise ValueError("invalid seed or duplicate node")
    seen = set()
    for a, b, kind in edges:
        if a not in universe or b not in universe or (a, b) in seen or kind not in ("open", "closed", "unknown"):
            raise ValueError("invalid edge")
        seen.add((a, b))

    def closure(allowed):
        reached = {seed}
        pending = [seed]
        adjacency = {n: [] for n in nodes}
        for a, b, kind in edges:
            if kind in allowed:
                adjacency[a].append(b)
        while pending:
            for b in adjacency[pending.pop()]:
                if b not in reached:
                    reached.add(b)
                    pending.append(b)
        return sorted(reached)

    return {"direct": sorted(b for a, b, k in edges if a == seed and k == "open"),
            "lower": closure({"open"}), "upper": closure({"open", "unknown"})}


def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    case = fixture()
    print(json.dumps(analyze(case["nodes"], case["seed"], case["edges"])))
