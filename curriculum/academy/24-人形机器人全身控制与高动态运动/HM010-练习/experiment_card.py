"""Offline textbook card over paper color counts. No engine or device."""
from collections import Counter

REQUIRED = ("baseline", "parity_trap", "unknown_mark")
SPEC = {
    "baseline": ("A","A","B","B"),
    "parity_trap": ("A","A","A","B"),
    "unknown_mark": ("A","A","B","?"),
}
EXPECTED = {"baseline":"balanced", "parity_trap":"unbalanced", "unknown_mark":"unreadable"}
PACKS = {
    "complete": tuple(SPEC.items()),
    "missing_negative": tuple((k,v) for k,v in SPEC.items() if k!="parity_trap"),
    "duplicate": tuple(SPEC.items())+(("baseline",SPEC["baseline"]),),
    "label_swap": (("baseline",SPEC["parity_trap"]),("parity_trap",SPEC["baseline"]),
                   ("unknown_mark",SPEC["unknown_mark"])),
    "known_total_only": tuple((k, ("A","A","A","A") if k=="baseline" else v)
                              for k,v in SPEC.items()),
}


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def direct(tokens):
    if set(tokens)-{"A","B"}:
        return "unreadable"
    return "balanced" if tokens.count("A")==tokens.count("B") else "unbalanced"


def counted(tokens):
    counts = Counter(tokens)
    if any(k not in ("A","B") for k in counts):
        return "unreadable"
    return "balanced" if counts["A"]-counts["B"]==0 else "unbalanced"


def audit(rows):
    keys = tuple(label for label,_ in rows)
    if len(set(keys)) != len(keys):
        return "invalid_duplicate", ()
    if set(keys) != set(REQUIRED):
        return "coverage_incomplete", ()
    by_name = dict(rows)
    observed = tuple(direct(by_name[label]) for label in REQUIRED)
    checked = tuple(counted(by_name[label]) for label in REQUIRED)
    need(observed==checked,"routes")
    if any(by_name[label]!=SPEC[label] for label in REQUIRED):
        return "fixture_identity_mismatch", observed
    return ("pass_paper_card" if observed==tuple(EXPECTED.values()) else "output_mismatch",
            observed)


def main():
    expected = ("pass_paper_card","coverage_incomplete","invalid_duplicate",
                "fixture_identity_mismatch","fixture_identity_mismatch")
    for (name,rows),tag in zip(PACKS.items(),expected,strict=True):
        label, outcomes = audit(rows)
        need(label==tag,name)
        print(name, "status="+label, "outcomes="+(",".join(outcomes) or "not_reported"),
              "engine=not_run")
    need(audit(tuple(reversed(PACKS["complete"])))==audit(PACKS["complete"]), "order_independent")
    print("checks=baseline_and_negatives,unique_case_ids,fixture_bound_labels,deterministic_order")


if __name__ == "__main__":
    main()
