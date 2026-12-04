"""Independent expectations and audit invariant checker."""
import json
import sys
from pathlib import Path

TRUTH = """
QUEUED QUEUED PAPER_COMMIT FENCED NEW_SESSION
STALE_GENERATION STALE_GENERATION QUEUED WAIT_CANCEL_EVIDENCE UNMATCHED_ACK
CANCEL_ACKED WAIT_CANCEL_EVIDENCE CANCEL_ACKED DUPLICATE_ACK DUPLICATE_SUBMIT
IGNORED_DISCONNECT QUEUED FENCED OFFLINE REFUSED_RECONNECT
NEW_SESSION UNMATCHED_ACK QUEUED CANCEL_ACKED CANCEL_ACKED PAPER_COMMIT
QUEUED DUPLICATE_SUBMIT PAPER_COMMIT NOT_QUEUED UNMATCHED_ACK
""".split()
EFFECTS = [[3, 1, "A"], [26, 3, "C"], [29, 3, "D"]]
FENCES = {4: [[1, "A"], [1, "B"]], 18: [[2, "A"], [2, "C"]]}
PARENTS = {11: 4, 13: 4, 14: 4, 24: 18, 25: 18}


def verify(r):
    rows = r["history"]
    if r["kind"] != "BF089-paper-v1" or [z["decision"] for z in rows] != TRUTH:
        raise ValueError("fixed decisions")
    if r["paper_effects"] != EFFECTS:
        raise ValueError("fixed zero-extra-effect expectation")
    if {z["seq"]: z["emitted"] for z in rows if z["emitted"]} != FENCES:
        raise ValueError("fence intent set")
    if {z["seq"]: z["parent"] for z in rows if z["parent"] is not None} != PARENTS:
        raise ValueError("audit order")
    outstanding = set()
    epoch, online = 1, True
    for i, z in enumerate(rows, 1):
        event, gen, name = z["event"]
        decision = z["decision"]
        if z["seq"] != i:
            raise ValueError("noncontiguous audit")
        if decision == "NEW_SESSION":
            if event != "reconnect" or gen != epoch + 1 or online:
                raise ValueError("bad session transition")
            epoch, online = gen, True
        if decision == "FENCED":
            if event != "disconnect" or gen != epoch or not online:
                raise ValueError("bad fence")
            online = False
            outstanding.update(tuple(k) for k in z["emitted"])
        if decision == "CANCEL_ACKED":
            if event != "cancel_ack" or (gen, name) not in outstanding or z["parent"] >= i:
                raise ValueError("unsolicited ack")
            outstanding.remove((gen, name))
        if decision == "PAPER_COMMIT":
            if event != "commit" or not online or gen != epoch or outstanding:
                raise ValueError("unauthorized paper effect")
        if (z["epoch"], z["online"]) != (epoch, online):
            raise ValueError("false era snapshot")
    if outstanding:
        raise ValueError("final unresolved cancellation")
    print("BF089 PASS: 31 audit steps, 3 paper effects, all cancellation intents acknowledged")


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).parent / "demo/report.json"
    verify(json.loads(path.read_text(encoding="utf-8")))
