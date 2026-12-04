import argparse
from itertools import permutations
import json
from pathlib import Path


CASES = {
    "symmetric": ([[2, 2], [2, 2]], []),
    "independent_label": ([[2, 2], [2, 2]], [(0, 1), (1, 0)]),
    "greedy_trap": ([[1, 2], [1, 9]], []),
    "partial_certainty": ([[2, 2, 8], [2, 2, 8], [8, 8, 1]], []),
    "no_full": ([[1, 2], [1, 3]], [(0, 1), (1, 1)]),
    "cheap_forbidden": ([[0, 3], [3, 0]], [(0, 0)]),
    "uncertain_scope": (None, []),
}


def solve(cost, blocked):
    if cost is None:
        return {"status": "missing_scope", "optimum": None, "solutions": None,
                "forced": None, "diagonal_counts": None}
    n = len(cost)
    if n == 0 or any(len(row) != n for row in cost):
        raise ValueError("nonempty square matrix required")
    denied = set(blocked)
    candidates = {}
    for p in permutations(range(n)):
        if any((i, j) in denied for i, j in enumerate(p)):
            continue
        candidates[p] = sum(cost[i][j] for i, j in enumerate(p))
    if not candidates:
        return {"status": "infeasible", "optimum": None, "solutions": [],
                "forced": [], "diagonal_counts": []}
    value = min(candidates.values())
    winners = [p for p, score in candidates.items() if score == value]
    edge_sets = [set(enumerate(p)) for p in winners]
    return {"status": "unique" if len(winners) == 1 else "multiple",
            "optimum": value, "solutions": [list(p) for p in winners],
            "forced": [list(e) for e in sorted(set.intersection(*edge_sets))],
            "diagonal_counts": sorted({sum(i == j for i, j in enumerate(p)) for p in winners})}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", required=True, type=Path)
    args = cli.parse_args()
    report = {k: solve(*pair) for k, pair in CASES.items()}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n",
                                               encoding="utf-8")
    

if __name__ == "__main__":
    main()
