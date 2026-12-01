"""Synthetic coursework capstone check; never approves operation."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
REQUIRED = {"R1": "pass", "R2": "refused", "R3": "restored_snapshot"}

def assess(packet):
    blockers = []
    if packet.get("scope") != "offline_coursework":
        blockers.append("scope")
    revision = packet.get("revision")
    if not isinstance(revision, str) or not revision.strip():
        blockers.append("revision")
    evidence = packet.get("evidence", {})
    for key, expected in REQUIRED.items():
        if key not in evidence:
            blockers.append("missing:" + key)
            continue
        row = evidence[key]
        if row.get("revision") != revision:
            blockers.append("revision_mismatch:" + key)
        if row.get("outcome") != expected:
            blockers.append("mismatch:" + key)
    risks = packet.get("open_risks", [])
    if not risks:
        blockers.append("open_risk_register_absent")
    for row in risks:
        if any(not isinstance(row.get(field), str) or not row[field].strip()
               for field in ("id", "owner_role", "next_evidence")):
            blockers.append("risk_incomplete")
        if row.get("blocks_offline") is True:
            blockers.append("risk_blocks_offline:" + row.get("id", "missing_id"))
    return {"offline_acceptance_candidate": not blockers, "real_operation_approved": False,
            "rollback_executed_by_checker": False, "blockers": blockers,
            "open_risks": [row.get("id") for row in risks]}

if __name__ == "__main__":
    samples = json.loads((ROOT / "packets.json").read_text(encoding="utf-8"))
    print(json.dumps({key: assess(packet) for key, packet in samples.items()}, indent=2, sort_keys=True))
