"""Paper-only evidence review, no production or board I/O."""
import json
from pathlib import Path

SCOPE = {
    "schematic_summary": "schematic intent",
    "layout_summary": "mechanical and layout",
    "thermal_note": "thermal",
    "rule_summary": "declared rule scope",
    "protection_observation": "independent observer evidence",
}


def check(candidate, approvals):
    if not isinstance(candidate, str) or not candidate:
        raise ValueError("missing paper candidate revision")
    findings = []
    for field, purpose in SCOPE.items():
        row = approvals.get(field)
        if row is None:
            findings.append((field, "missing"))
        elif row.get("revision") != candidate:
            findings.append((field, "wrong_revision"))
        elif row.get("role") != purpose:
            findings.append((field, "out_of_scope"))
        elif row.get("state") != "supports_paper_claim":
            findings.append((field, "does_not_support"))
        elif field == "protection_observation" and row.get("independent") is not True:
            findings.append((field, "independence_unverified"))
    return {"findings": findings,
            "paper_review": "paper_ready_for_discussion" if not findings else "paper_blocked",
            "real_manufacturing_release": "not_evaluated"}


def cases():
    return json.loads(Path(__file__).with_name("纸面审查包.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    print("SYNTHETIC EVIDENCE ONLY. No release.")
    for name, item in cases().items():
        print(name, check(item["candidate"], item["records"]))
