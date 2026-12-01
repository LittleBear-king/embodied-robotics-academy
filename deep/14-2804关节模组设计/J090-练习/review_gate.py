"""J090 paper acceptance ledger; never equipment release or authorization."""
import json
from pathlib import Path

REQ=("direction_and_power","thermal_window","geometry_refusal","measurement_budget")
BLOCKS={"no_hardware_test","no_release_authority"}
STATES={"synthetic_replayed","missing","failed","not_applicable"}


def assess(packet):
    if set(packet)!={"pack_id","requested_use","evidence","known_blocks"}:
        raise ValueError("malformed assessment packet")
    if packet["pack_id"]!="paper_rev2" or set(packet["known_blocks"])!=BLOCKS:
        raise ValueError("required paper provenance or blockers absent")
    evidence=packet["evidence"]
    if set(evidence)-set(REQ):
        raise ValueError("unsupported evidence key")
    report={}
    for key in REQ:
        item = evidence.get(key)
        if item is None:
            report[key]="missing"
            continue
        if set(item)!={"state","scope","record"} or item["state"] not in STATES:
            raise ValueError("bad evidence declaration")
        if item["scope"]!=packet["pack_id"]:
            report[key]="scope_mismatch"
        elif not isinstance(item["record"],str) or not item["record"]:
            report[key]="missing_provenance"
        elif item["state"]!="synthetic_replayed":
            report[key]=item["state"]
        else:
            report[key]="paper_accounted"
    defects=[k for k,v in report.items() if v!="paper_accounted"]
    if packet["requested_use"]!="offline_learning":
        status="requested_use_denied"
    elif defects:
        status="insufficient_paper_evidence"
    else:
        status="paper_set_reproducible_under_declared_scope"
    return {"status":status,"ledger":report,"unresolved":defects,"real_release":"denied",
            "retained_blockers":sorted(BLOCKS)}


if __name__=="__main__":
    p=Path(__file__).with_name("evidence_packets.json")
    for case,d in json.loads(p.read_text(encoding="utf-8")).items():
        print(case,json.dumps(assess(d),sort_keys=True,ensure_ascii=False))
