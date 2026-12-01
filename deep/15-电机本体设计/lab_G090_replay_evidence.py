"""Pure paper evidence versioning and replay states; no actual diagnosis or certification."""
ROOTS = {
    "geometry_check": ("geometry",),
    "lane_schema": ("manifest",),
    "thermal_check": ("model", "lane_schema"),
    "comparison_summary": ("thermal_check", "geometry_check"),
}
BASE = {"manifest": "m1", "model": "c1", "geometry": "g1", "note": "v1"}


def inputs(node, trail=()):
    if node in trail:
        raise ValueError("circular evidence")
    if node not in ROOTS:
        return {node}
    return set().union(*(inputs(dep, (*trail, node)) for dep in ROOTS[node]))


def audit(node, prior, current):
    fields = inputs(node)
    if any(prior.get(k) is None or current.get(k) is None for k in fields):
        return "NO_VERSION_EVIDENCE"
    if any(prior[k] != current[k] for k in fields):
        return "REVIEW_DEPENDENCY_CHANGED"
    return "SAME_DOCUMENTED_PAPER_DEPENDENCIES_ONLY"


def replay(baseline_seen, attempt_has_scope, attempt_outcome):
    if baseline_seen is not True:
        return "BASELINE_NOT_ESTABLISHED"
    if not attempt_has_scope or attempt_outcome is None:
        return "ORIGINAL_OBSERVED__REPLAY_UNKNOWN"
    if attempt_outcome:
        return "ORIGINAL_OBSERVED__REPLAY_OBSERVED"
    return "ORIGINAL_OBSERVED__NOT_SEEN_IN_DECLARED_REPLAY"


def verify():
    hand = {"geometry_check": {"geometry"}, "lane_schema": {"manifest"},
            "thermal_check": {"manifest", "model"},
            "comparison_summary": {"manifest", "model", "geometry"}}
    assert {node: inputs(node) for node in ROOTS} == hand
    for changed in BASE:
        for node, dep in hand.items():
            assert audit(node, BASE, BASE | {changed: "changed"}) == (
                "REVIEW_DEPENDENCY_CHANGED" if changed in dep else "SAME_DOCUMENTED_PAPER_DEPENDENCIES_ONLY")
    assert audit("comparison_summary", BASE, BASE | {"manifest": None}) == "NO_VERSION_EVIDENCE"
    assert audit("lane_schema", BASE, BASE | {"model": None}) == "SAME_DOCUMENTED_PAPER_DEPENDENCIES_ONLY"
    assert replay(True, True, False) == "ORIGINAL_OBSERVED__NOT_SEEN_IN_DECLARED_REPLAY"
    assert replay(True, True, True) == "ORIGINAL_OBSERVED__REPLAY_OBSERVED"
    assert replay(True, False, False) == replay(True, True, None) == "ORIGINAL_OBSERVED__REPLAY_UNKNOWN"
    assert replay(None, True, False) == "BASELINE_NOT_ESTABLISHED"
    print("PASS: independent scope sets, changed vs unrelated vs unknown, replay preserves original evidence")
    print("Invented replay roles only; no inspection, actual qualification or operation.")


if __name__ == "__main__":
    verify()
