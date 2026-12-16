"""Inert sample and origin identifiers; no model or source data are used."""
from collections import Counter, defaultdict

LINEAGE = [
    ("train-raw", "A", None),
    ("train-crop", "A", "train-raw"),
    ("eval-raw", "B", None),
    ("eval-crop", "B", "eval-raw"),
    ("eval-late", "C", None),
    ("eval-gap", "D", None),
]
ASSIGNMENT = [
    ("train-raw", "train"), ("train-crop", "train"),
    ("eval-raw", "eval"), ("eval-crop", "eval"),
    ("eval-late", "eval"), ("eval-gap", "eval"),
]
OUTCOMES = [("eval-raw", "pass"), ("eval-crop", "pass"), ("eval-late", "fail")]


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(records):
    result = {}
    for key, value in records:
        need(key not in result, "duplicate-key")
        result[key] = value
    return result


def audit(lineage, assignments, outcomes):
    nodes = unique((key, (group, parent)) for key, group, parent in lineage)
    parts = unique(assignments)
    observed = unique(outcomes)
    need(set(parts) == set(nodes), "partition-coverage")
    need(set(parts.values()) <= {"train", "eval"}, "unknown-partition")
    groups = defaultdict(set)
    for key, (group, _) in nodes.items():
        path = set()
        node = key
        while node is not None:
            need(node in nodes, "unknown-parent")
            need(node not in path, "ancestry-cycle")
            path.add(node)
            ancestor_group, node = nodes[node]
            need(ancestor_group == group, "group-ancestry-conflict")
        groups[group].add(parts[key])
    need(all(len(regions) == 1 for regions in groups.values()), "cross-split-group")
    expected = {key for key in nodes if parts[key] == "eval"}
    need(set(observed) <= expected, "unexpected-outcome")
    need(set(observed.values()) <= {"pass", "fail"}, "unknown-outcome")
    result = Counter(observed.values())
    eval_groups = {nodes[key][0] for key in expected}
    return len(expected), len(eval_groups), len(observed), result["pass"], result["fail"]


def main():
    result = audit(LINEAGE, ASSIGNMENT, OUTCOMES)
    need(result == (4, 3, 3, 2, 1), "independent summary witness")
    need(audit(list(reversed(LINEAGE)), list(reversed(ASSIGNMENT)),
               list(reversed(OUTCOMES))) == result, "row-order invariance")
    cases = (
        ("duplicate-key", LINEAGE, ASSIGNMENT, OUTCOMES + [("eval-raw", "pass")]),
        ("partition-coverage", LINEAGE, ASSIGNMENT[:-1], OUTCOMES),
        ("unknown-parent", LINEAGE[:-1] + [("eval-gap", "D", "absent")], ASSIGNMENT, OUTCOMES),
        ("ancestry-cycle", [("train-raw", "A", "train-crop")] + LINEAGE[1:], ASSIGNMENT, OUTCOMES),
        ("group-ancestry-conflict", [LINEAGE[0], ("train-crop", "Z", "train-raw")] + LINEAGE[2:],
         ASSIGNMENT, OUTCOMES),
        ("cross-split-group", LINEAGE, [ASSIGNMENT[0], ("train-crop", "eval")] + ASSIGNMENT[2:], OUTCOMES),
        ("unexpected-outcome", LINEAGE, ASSIGNMENT, OUTCOMES + [("train-raw", "pass")]),
    )
    print("eval expected=4, origin groups=3, observed=3, pass=2, fail=1, missing=1")
    print("pass/observed=2/3; observed/expected=3/4; no inference on missing")
    print("reversed record order: unchanged")
    for reason, lineage, assignments, outcomes in cases:
        try:
            audit(lineage, assignments, outcomes)
        except ValueError as error:
            need(str(error) == reason, "wrong-rejection")
        else:
            raise RuntimeError(f"missing expected rejection: {reason}")
        print(f"rejected: {reason}")
    print("synthetic identifiers only; no data collection, training or evaluation")

if __name__ == "__main__":
    main()
