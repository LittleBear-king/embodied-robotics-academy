"""Inert handoff coordinates only; no actual series, stock, stations, release or change."""
from json import loads
from pathlib import Path

FIXTURE = Path(__file__).with_name("paper_handoff.json")
MODELS = ("paper-A", "paper-B")


def classify(plan, model, seq):
    if seq is None or model not in MODELS:
        return "unresolved"
    lo, hi = plan[model]
    return "touched" if lo <= seq <= hi else "outside"


def audit(packet):
    plan = packet["scope"]
    identities = [(m, seq) for m, seq, _, _ in packet["objects"] if seq is not None]
    bad_packet = (
        not packet["objects"] or len(identities) != len(set(identities))
        or plan.get("scope_version") != "paper-r2"
        or packet["evidence"] != {"prior_record": "preserved", "authorization": "not reviewed", "actual_action": "none"}
    )
    rows = [(classify(plan, mdl, seq), mdl, seq, lot, cell) for mdl, seq, lot, cell in packet["objects"]]
    touched = {(m, n) for s, m, n, _, _ in rows if s == "touched"}
    populations = packet["inventory"], packet["stations"]
    missing = {(m,n) for s,m,n,l,c in rows if s=="touched" and
               (populations[0].get(l)!="paper-lot-observed" or
                populations[1].get(c)!="paper-independent-proof")}
    if bad_packet or any(s == "unresolved" for s, *_ in rows) or missing:
        status = "INCOMPLETE_PAPER_HANDOFF"
    else:
        status = "PAPER_ROLES_COMPLETE_NOT_RELEASE"
    return status, touched, missing


def verify():
    packet = loads(FIXTURE.read_text(encoding="utf-8"))
    expected = {("paper-A",120),("paper-B",202)}  # Hand calculation, not via classify.
    assert audit(packet) == ("PAPER_ROLES_COMPLETE_NOT_RELEASE", expected, set())
    assert packet["evidence"] == {
        "prior_record": "preserved", "authorization": "not reviewed", "actual_action": "none"}
    lost = packet | {"stations": packet["stations"] | {"S3": "screen-only"}}
    assert audit(lost) == ("INCOMPLETE_PAPER_HANDOFF", expected, {("paper-B",202)})
    inventory_missing = packet | {"inventory": {"I1": "recorded-historic", "I3": "paper-lot-observed"}}
    assert audit(inventory_missing) == ("INCOMPLETE_PAPER_HANDOFF", expected, {("paper-A",120)})
    assert audit(packet | {"objects": packet["objects"]+[["paper-B",None,"I3","S3"]]})[0] == "INCOMPLETE_PAPER_HANDOFF"
    assert classify(packet["scope"], "paper-A", 125) == "touched"
    assert classify(packet["scope"], "paper-A", 126) == "outside"
    assert classify(packet["scope"], "not-listed", 120) == "unresolved"
    assert audit(packet | {"objects": packet["objects"] + packet["objects"][:1]})[0] == "INCOMPLETE_PAPER_HANDOFF"
    assert audit(packet | {"evidence": packet["evidence"] | {"prior_record": "missing"}})[0] == "INCOMPLETE_PAPER_HANDOFF"
    print("PASS: independent touched serials, source and station linkage, screen-only and missing refused")
    print("Synthetic views only. No actual inventory, equipment, authorization or change.")


if __name__ == "__main__":
    verify()
