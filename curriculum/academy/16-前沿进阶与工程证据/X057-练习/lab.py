import argparse
from itertools import combinations
import json
from pathlib import Path


PATHS = ((0, 1, 2, 1, 0), (0, 2, 3, 2, 0),
         (0, -1, -2, -1, 0), (0, -2, -3, -2, 0), (0, 0, 0, 0, 0))


def case(size, k, metric):
    rows = PATHS[:size]
    grid = range(len(rows[0])) if metric == "aligned" else (0, len(rows[0]) - 1)
    distances = [[sum(abs(a[t] - b[t]) for t in grid) for b in rows] for a in rows]
    all_scores = []
    for centers in combinations(range(size), k):
        choices = []
        cost = 0
        for row in distances:
            smallest = min(row[c] for c in centers)
            cost += smallest
            choices.append([c for c in centers if row[c] == smallest])
        all_scores.append((cost, list(centers), choices))
    optimum = min(row[0] for row in all_scores)
    return {"matrix": distances, "cost": optimum, "winners": [
        {"medoids": centers, "nearest_sets": choices}
        for cost, centers, choices in all_scores if cost == optimum]}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", required=True, type=Path)
    args = cli.parse_args()
    scenarios = {"aligned_k1": (4, 1, "aligned"), "aligned_k2": (4, 2, "aligned"),
                 "endpoint_k2": (4, 2, "endpoint"), "bridge_k2": (5, 2, "aligned")}
    report = {key: case(*case_args) for key, case_args in scenarios.items()}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
