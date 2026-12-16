import json

ALIGN = ("target", "base", "case_id", "input_contract", "scope")
IDENTITY = ("runtime_id", "artifact_id")
STAGES = ("catalog", "observed", "opened", "output")
REF = {"target": "paper-A", "base": "paper-base-1", "case_id": "grid-1",
       "input_contract": "one-label", "scope": "one-answer",
       "runtime_id": "paper-R0", "artifact_id": "paper-F0",
       "stage": "output", "value": 12, "credits": 8}
CANDIDATE = dict(REF, runtime_id="paper-R1", artifact_id="paper-F1", credits=6)


def require(ok, error):
    if not ok:
        raise ValueError(error)


def compare(a, b):
    for r in (a, b):
        require(r["stage"] in STAGES, "bad stage")
    missing = [k for k in ALIGN + IDENTITY if not a.get(k) or not b.get(k)]
    changed = [k for k in ALIGN if a.get(k) and b.get(k) and a[k] != b[k]]
    identity_changes = [k for k in IDENTITY if a.get(k) and b.get(k) and a[k] != b[k]]
    passed = (a["stage"] == b["stage"] == "output" and
              type(a.get("value")) is type(b.get("value")) is int and
              a["value"] == b["value"] == 12)
    state = ("missing" if missing else "different_context" if changed else
             "insufficient_stage" if a["stage"] != "output" or b["stage"] != "output"
             else "different_output" if not passed else
             "missing_count" if not all(type(r.get("credits")) is int and
                                        r["credits"] >= 0 for r in (a,b))
             else "paired_paper_record")
    return {"state": state, "missing": missing, "changed": changed,
            "identity_changes": identity_changes,
            "credit_delta": b["credits"] - a["credits"]
            if state == "paired_paper_record" else None}


def main():
    scenarios = (
        ("paired", CANDIDATE, "paired_paper_record"),
        ("target_change", dict(CANDIDATE, target="paper-B"), "different_context"),
        ("scope_change", dict(CANDIDATE, scope="paper-whole"), "different_context"),
        ("input_change", dict(CANDIDATE, input_contract="two-labels"), "different_context"),
        ("catalog_only", dict(CANDIDATE, stage="catalog"), "insufficient_stage"),
        ("opened_only", dict(CANDIDATE, stage="opened"), "insufficient_stage"),
        ("output_wrong", dict(CANDIDATE, value=13), "different_output"),
        ("missing_artifact", dict(CANDIDATE, artifact_id=None), "missing"),
        ("count_unknown", dict(CANDIDATE, credits=None), "missing_count"),
    )
    result = {}
    for name, card, expect in scenarios:
        row = compare(REF, card)
        require(row["state"] == expect, name)
        require(row["credit_delta"] == (-2 if name == "paired" else None), name)
        result[name] = row
    require(result["paired"]["identity_changes"] == list(IDENTITY), "treatment bundle")
    require(result["scope_change"]["changed"] == ["scope"], "scope witness")
    require(result["missing_artifact"]["missing"] == ["artifact_id"], "artifact witness")
    require(compare(dict(REF, value=13), dict(CANDIDATE, value=13))["state"] ==
            "different_output", "wrong together")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
