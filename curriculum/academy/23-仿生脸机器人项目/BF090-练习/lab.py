"""Sealed synthetic bundles, in-memory selection only."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

CONTRACT = "paper-release-v1"
BASE = "1.2.0"
CAND = "1.3.0-rc.1"
LIMITS = ["auto-resume", "device-enumeration", "device-write", "live"]
START = ["paper-replay", "fixed-fixture", "text-report"]


def encode(obj):
    return (json.dumps(obj, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def make(kind):
    new = kind == CAND
    return dict(contract=CONTRACT, version=kind, startup=START.copy(),
                unsupported=LIMITS.copy(),
                data=dict(edges=[["intent","trajectory"],["trajectory","paper-model"],
                                 ["observation","diagnosis"]],
                          samples=dict(role="independent", unit="paper-cell", version=kind,
                                       times=[0,4,8,12], values=[0,2,4,6]),
                          deadline=4, clock="paper-tick",
                          owners={"face":"face-preview","neck":"neck-preview"},
                          released=["face","neck"],
                          pause=dict(mode="observed", hold_phase=2,
                                     anchor_phase=2, anchor_role="independent"),
                          asset=dict(version=kind, route="arch" if new else "old_arch",
                                     default=0, required_present=True),
                          files=["fixture"], sinks=["text"], probes=0,
                          session=dict(old=1, current=2, submitted=[1,2],
                                       cancel_seq=5, ack_seq=6,
                                       commit=[2,7])))


def gates(doc):
    d=doc["data"]
    s=d["samples"]
    p=d["pause"]
    a=d["asset"]
    q=d["session"]
    def verdict(expr):
        return "PASS" if expr else "FAIL"
    return {
        "BF081": verdict(d["edges"] == [["intent","trajectory"],["trajectory","paper-model"],
                                       ["observation","diagnosis"]]),
        "BF082": "UNKNOWN" if s["values"] is None else verdict(
            (s["role"],s["unit"],s["version"],d["clock"]) ==
            ("independent","paper-cell",doc["version"],"paper-tick")),
        "BF083": verdict(d["deadline"] == 4 and len(s["times"]) == 4 and s["times"][0] == 0
                         and all(0 < b-a <= 4 for a,b in zip(s["times"],s["times"][1:]))),
        "BF084": verdict(d["owners"] == {"face":"face-preview","neck":"neck-preview"}
                         and d["released"] == ["face","neck"]),
        "BF085": "UNKNOWN" if p["anchor_phase"] is None else verdict(
            p == dict(mode="observed",hold_phase=2,anchor_phase=2,anchor_role="independent")),
        "BF086": verdict(a == dict(version=doc["version"],
                                   route="arch" if doc["version"] == CAND else "old_arch",
                                   default=0,required_present=True)),
        "BF087": "UNKNOWN" if s["values"] is None or len(s["values"]) != 4 or s["role"]!="independent"
                 else verdict(s["values"] == [0,2,4,6]),
        "BF088": verdict((d["files"],d["sinks"],d["probes"]) == (["fixture"],["text"],0)),
        "BF089": verdict(q["old"] == 1 and q["current"] == 2 and q["submitted"] == [1,2]
                         and q["commit"][0] == 2 and q["cancel_seq"] < q["ack_seq"] < q["commit"][1]),
    }


def review(raw, version, digest, mode):
    if raw is None:
        return dict(state="MISSING", gates={})
    if sha(raw) != digest:
        return dict(state="DIGEST_MISMATCH", gates={})
    d=json.loads(raw)
    if d["version"] != version or d["contract"] != CONTRACT:
        return dict(state="IDENTITY_MISMATCH", gates={})
    if d["startup"] != START or d["unsupported"] != LIMITS:
        return dict(state="MANIFEST_REJECT", gates={})
    if mode != "paper":
        return dict(state="MODE_NOT_SUPPORTED", gates={})
    g=gates(d)
    return dict(state="PAPER_READY" if set(g.values()) == {"PASS"} else "GATE_REJECT", gates=g)


def report():
    base, cand = make(BASE),make(CAND)
    baseline = encode(base)
    candidate = encode(cand)
    base_ref, cand_ref = sha(baseline), sha(candidate)
    inventory = {"baseline":base_ref,"candidate":cand_ref}
    def scenario(name, changed=None, fallback=baseline, base_digest=base_ref,
                 raw=None, mode="paper", expected_ref=None):
        used = raw if raw is not None else candidate
        ref = cand_ref if expected_ref is None else expected_ref
        if changed:
            d=deepcopy(cand)
            changed(d)
            used=encode(d)
            ref=sha(used)  # deliberate internally bound semantic counterexample
        c=review(used,CAND,ref,mode)
        b=review(fallback,BASE,base_digest,"paper")
        active = (CAND if c["state"] == "PAPER_READY" and b["state"] == "PAPER_READY"
                  else BASE if b["state"] == "PAPER_READY" else None)
        return dict(name=name, current=active, candidate=c, rollback=b,
                    selection=("BLOCKED_MODE" if mode != "paper" else
                               "PAPER_CANDIDATE" if active==CAND else
                               "STAY_BASELINE" if active==BASE else "NO_ELIGIBLE_VERSION"))
    results=[
        scenario("good"),
        scenario("tamper",raw=candidate+b" "),
        scenario("wrong_identity",raw=baseline,expected_ref=base_ref),
        scenario("missing_rollback",fallback=None),
        scenario("wrong_rollback",fallback=candidate),
        scenario("unsupported",mode="live"),
        scenario("startup_extra",lambda d:d["startup"].append("probe")),
        scenario("unsupported_omitted",lambda d:d["unsupported"].remove("live")),
        scenario("wrong_role",lambda d:d["data"]["samples"].update(role="receipt")),
        scenario("long_tail",lambda d:d["data"]["samples"].update(times=[0,1,2,12])),
        scenario("stalled",lambda d:d["data"]["samples"].update(values=[0,0,0,0])),
        scenario("unseen",lambda d:d["data"]["samples"].update(values=None)),
        scenario("one_release",lambda d:d["data"].update(released=["face"])),
        scenario("missing_anchor",lambda d:d["data"]["pause"].update(anchor_phase=None)),
        scenario("asset_alias",lambda d:d["data"]["asset"].update(route="old_arch")),
        scenario("forbidden_edge",lambda d:d["data"]["edges"].append(["diagnosis","paper-model"])),
        scenario("device_probe",lambda d:d["data"].update(probes=1)),
        scenario("stale_commit",lambda d:d["data"]["session"].update(commit=[1,7])),
        scenario("premature_commit",lambda d:d["data"]["session"].update(commit=[2,6])),
    ]
    return dict(contract=CONTRACT, inventory=inventory, bundles={BASE:base,CAND:cand}, results=results)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    r=report()
    raw=encode(r)
    if a.new_dir is None:
        print(raw.decode(),end="")
    else:
        a.new_dir.mkdir()
        (a.new_dir/"report.json").write_bytes(raw)
        for version, bundle in r["bundles"].items():
            (a.new_dir/(version+".json")).write_bytes(encode(bundle))
