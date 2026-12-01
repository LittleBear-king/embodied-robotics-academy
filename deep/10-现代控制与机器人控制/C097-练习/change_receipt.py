"""Static synthetic change-sheet; never releases, deploys, or rolls anything back."""
from dataclasses import dataclass, replace
import sys
import unittest

GRAPH = {
    "clock-contract": (),
    "asset": (),
    "weights": (),
    "reader-notes": (),
    "aligned-log": ("clock-contract", "asset"),
    "local-review": ("aligned-log", "weights"),
    "boundary-claim": ("local-review", "asset"),
}


def invalidated(graph, changed):
    if set(changed) - set(graph):
        raise ValueError("unknown change")
    memo, stack = {}, set()

    def visit(node):
        if node in memo:
            return memo[node]
        if node in stack or node not in graph:
            raise ValueError("cyclic or incomplete graph")
        stack.add(node)
        inherited = [visit(parent) for parent in graph[node]]
        memo[node] = node in changed or any(inherited)
        stack.remove(node)
        return memo[node]

    return tuple(sorted(k for k in graph if visit(k)))


@dataclass(frozen=True)
class Candidate:
    label: str
    artifact: str
    schema: str
    snapshot: str
    evidence: frozenset[str]


V1 = Candidate("old", "v1", "s1", "before", frozenset({"boundary-claim"}))
V2 = Candidate("new", "v2", "s2", "after", frozenset({"boundary-claim"}))


def row(candidate, *, artifact, schema, snapshot, invalid):
    reasons = []
    for label, a, b in (("artifact", candidate.artifact, artifact),
                        ("schema", candidate.schema, schema),
                        ("snapshot", candidate.snapshot, snapshot)):
        if a != b:
            reasons.append(f"mismatch:{label}")
    if "boundary-claim" not in candidate.evidence:
        reasons.append("missing:boundary-claim")
    for item in sorted(candidate.evidence & set(invalid)):
        reasons.append(f"recheck:{item}")
    return "PAPER_ONLY_NO_DEPLOY_OR_ROLLBACK", tuple(reasons)


class Tests(unittest.TestCase):
    def test_transitive_impact_and_independent_notes(self):
        self.assertEqual(invalidated(GRAPH, {"clock-contract"}),
                         ("aligned-log", "boundary-claim", "clock-contract", "local-review"))
        self.assertEqual(invalidated(GRAPH, {"reader-notes"}), ("reader-notes",))

    def test_all_ancestors_rechecked(self):
        self.assertEqual(invalidated(GRAPH, {"weights", "asset"}),
                         ("aligned-log", "asset", "boundary-claim", "local-review", "weights"))

    def test_reject_bad_dependency_model(self):
        for graph in ({"a": ("b",), "b": ("a",)}, {"a": ("b",)}):
            with self.assertRaises(ValueError):
                invalidated(graph, {"a"})
        with self.assertRaises(ValueError):
            invalidated(GRAPH, {"unknown"})

    def test_current_candidate_and_naive_rollback(self):
        env = dict(artifact="v2", schema="s2", snapshot="after",
                   invalid=invalidated(GRAPH, {"clock-contract"}))
        self.assertEqual(row(V2, **env)[1], ("recheck:boundary-claim",))
        self.assertEqual(row(V1, **env)[1],
                         ("mismatch:artifact", "mismatch:schema", "mismatch:snapshot",
                          "recheck:boundary-claim"))

    def test_formally_matching_candidate_never_executes(self):
        env = dict(artifact="v1", schema="s1", snapshot="before", invalid=())
        self.assertEqual(row(V1, **env), ("PAPER_ONLY_NO_DEPLOY_OR_ROLLBACK", ()))
        self.assertIn("missing:boundary-claim", row(replace(V1, evidence=frozenset()), **env)[1])


if __name__ == "__main__":
    if "--demo" in sys.argv:
        impacted = invalidated(GRAPH, {"clock-contract"})
        print(impacted)
        for c in (V1, V2):
            print(c.label, row(c, artifact="v2", schema="s2", snapshot="after", invalid=impacted))
    else:
        unittest.main()
