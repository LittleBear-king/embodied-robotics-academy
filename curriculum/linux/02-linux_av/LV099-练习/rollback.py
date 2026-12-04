"""A frozen, in-memory rollback evidence exercise. No shell, devices or files."""
import hashlib
import itertools
import json
import sys
from dataclasses import dataclass, replace

def tag(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

PLAN="paper-rollback-lv099-v1"
INCIDENT="toy-window-17"
MATERIAL=("image","config","schema_reader","fixture")
LOCK=tuple(tag(x+"/old") for x in MATERIAL)
RISKY=tuple(tag(x+"/new") for x in MATERIAL)
SCOPES=("state_readback","durable_cursor","old_failure_replay","application_endpoint",
        "hardware_display","hardware_audio")
REQUIRED=frozenset(SCOPES[:4])
STATES=("pass","fail","not-run","no-evidence")
EPOCH, CUTOVER, STOP, EXPECTED_CURSOR=8, 40, 80, 5

@dataclass(frozen=True)
class Candidate:
    plan: str
    incident: str
    epoch: int
    locked: tuple
    reader_schema: int
    observed_schema: int
    owner: str
    policy: str

@dataclass(frozen=True)
class Receipt:
    plan: str
    incident: str
    epoch: int
    locked: tuple
    scope: str
    endpoint: str
    evidence_id: str | None
    at: int | None
    status: str
    value: object

BASE=Candidate(PLAN,INCIDENT,EPOCH,LOCK,2,2,"release-owner","narrow-ok")
ENDPOINTS=dict(zip(SCOPES,("old-reader","durable-commit","replay-adopted","receiver-adopted",
                          "panel-light","audio-render")))
VALUES={
    "state_readback":(2,"roundtrip-ok"),
    "durable_cursor":(EXPECTED_CURSOR,1),
    "old_failure_replay":(6,0,0),
    "application_endpoint":(6,14),
    "hardware_display":(3,20),
    "hardware_audio":(3,11),
}

class Reject(ValueError):
    pass

def must(cond,reason):
    if not cond:
        raise Reject(reason)

def validate_value(scope,value):
    must(type(value) is tuple,"value-type")
    if scope=="state_readback":
        must(len(value)==2 and type(value[0]) is int and value[0]>0 and
             value[1] in ("roundtrip-ok","roundtrip-bad"),"readback-format")
        ok=value==(2,"roundtrip-ok")
    else:
        size=3 if scope=="old_failure_replay" else 2
        must(len(value)==size and all(type(x) is int and x>=0 for x in value),"numeric-format")
        if scope=="durable_cursor":
            ok=value==(EXPECTED_CURSOR,1)
        elif scope=="old_failure_replay":
            must(value[1]+value[2]<=value[0],"replay-denominator")
            ok=value==(6,0,0)
        elif scope=="application_endpoint":
            ok=value[0]==6 and value[1]<=14
        elif scope=="hardware_display":
            ok=value[0]==3 and value[1]<=20
        else:
            ok=value[0]==3 and value[1]<=11
    return "pass" if ok else "fail"

def rating(statuses,policy):
    fail={s for s,v in statuses.items() if v=="fail"}
    unknown={s for s,v in statuses.items() if v in ("not-run","no-evidence")}
    if fail:
        decision="HOLD-KNOWN-FAILURE"
    elif unknown & REQUIRED:
        decision="HOLD-REQUIRED-UNKNOWN"
    elif not unknown:
        decision="FULL-PAPER-ELIGIBLE"
    elif policy=="narrow-ok":
        decision="RESTRICTED-PAPER-ELIGIBLE"
    else:
        decision="HOLD-SCOPE-POLICY"
    return decision,sorted(fail),sorted(unknown)

def validate(candidate,receipts):
    must(candidate.plan==PLAN and candidate.incident==INCIDENT,"candidate-context")
    must(type(candidate.epoch) is int and candidate.epoch==EPOCH,"candidate-epoch")
    must(candidate.owner=="release-owner","owner")
    must(candidate.policy in ("narrow-ok","full-only"),"scope-policy")
    must(type(candidate.reader_schema) is int and type(candidate.observed_schema) is int and
         candidate.reader_schema>0 and candidate.observed_schema>0,"schema-type")
    evidence,states,seen={}, {}, set()
    for r in receipts:
        must((r.plan,r.incident,r.epoch,r.locked)==(PLAN,INCIDENT,candidate.epoch,candidate.locked),
             "receipt-context")
        must(r.scope in SCOPES and r.scope not in evidence,"scope-unique")
        must(r.endpoint==ENDPOINTS[r.scope],"endpoint")
        must(r.status in STATES,"status")
        if r.status in ("not-run","no-evidence"):
            must((r.evidence_id,r.at,r.value)==(None,None,None),"unknown-payload")
        else:
            must(type(r.evidence_id) is str and r.evidence_id and r.evidence_id not in seen,
                 "evidence-identity")
            seen.add(r.evidence_id)
            must(type(r.at) is int and CUTOVER<=r.at<STOP,"window")
            must(validate_value(r.scope,r.value)==r.status,"result-contradiction")
        states[r.scope]=r.status
        evidence[r.scope]={"endpoint":r.endpoint,"status":r.status,"evidence_id":r.evidence_id,
                           "at":r.at,"value":r.value}
    must(set(evidence)==set(SCOPES),"scope-missing")
    raw_decision,fail,unknown=rating(states,candidate.policy)
    blockers=[]
    if candidate.locked!=LOCK:
        blockers.append("wrong-locked-materials")
    if candidate.reader_schema!=2 or candidate.observed_schema!=candidate.reader_schema:
        blockers.append("reader-state-incompatible")
    if states["state_readback"] in ("pass","fail"):
        must(evidence["state_readback"]["value"][0]==candidate.observed_schema,
             "schema-readback-conflict")
    decision="HOLD-IDENTITY-OR-COMPATIBILITY" if blockers else raw_decision
    enabled=["offline-logical"] if decision in ("FULL-PAPER-ELIGIBLE","RESTRICTED-PAPER-ELIGIBLE") else []
    if decision=="FULL-PAPER-ELIGIBLE":
        enabled += ["paper-hardware-display","paper-hardware-audio"]
    return {"decision":decision,"scope_result":raw_decision,"blocked_on":blockers,"known_fail":fail,
            "unknown":unknown,"allowed_in_paper_plan":enabled,"receipts":evidence}

def receipt(scope,status="pass",value=None):
    unk=status in ("not-run","no-evidence")
    return Receipt(PLAN,INCIDENT,EPOCH,LOCK,scope,ENDPOINTS[scope],
                   None if unk else "ev:"+scope,None if unk else CUTOVER,status,
                   None if unk else (VALUES[scope] if value is None else value))

GOOD=tuple(receipt(s) for s in SCOPES)
NARROW=GOOD[:4]+(receipt("hardware_display","not-run"),receipt("hardware_audio","no-evidence"))

def scenario():
    cursor_bad=GOOD[:1]+(receipt("durable_cursor","fail",(5,0)),)+GOOD[2:]
    unknown=GOOD[:2]+(receipt("old_failure_replay","no-evidence"),)+GOOD[3:]
    schema_bad=(receipt("state_readback","fail",(3,"roundtrip-bad")),)+GOOD[1:]
    regression=GOOD[:2]+(receipt("old_failure_replay","fail",(6,1,0)),)+NARROW[3:]
    return {
        "old_bundle_full":validate(BASE,GOOD),
        "capable_only_on_paper":validate(BASE,NARROW),
        "full_only_policy":validate(replace(BASE,policy="full-only"),NARROW),
        "durable_effect_missing":validate(BASE,cursor_bad),
        "required_replay_unknown":validate(BASE,unknown),
        "image_old_configuration_new":validate(replace(BASE,locked=LOCK[:1]+RISKY[1:2]+LOCK[2:]),
            tuple(replace(x,locked=LOCK[:1]+RISKY[1:2]+LOCK[2:]) for x in GOOD)),
        "old_reader_new_state":validate(replace(BASE,observed_schema=3),schema_bad),
        "known_regression_with_unknowns":validate(BASE,regression),
    }

def negatives():
    r=GOOD[0]
    def edit(**kw):
        return (replace(r,**kw),)+GOOD[1:]
    return (
        ("candidate-context",replace(BASE,plan="other"),GOOD),
        ("candidate-epoch",replace(BASE,epoch=7),GOOD),
        ("owner",replace(BASE,owner="helper"),GOOD),
        ("scope-policy",replace(BASE,policy="unknown"),GOOD),
        ("schema-type",replace(BASE,observed_schema=True),GOOD),
        ("receipt-context",BASE,edit(epoch=7)),
        ("receipt-context",BASE,edit(locked=RISKY)),
        ("scope-unique",BASE,GOOD+(r,)),
        ("scope-missing",BASE,GOOD[:-1]),
        ("endpoint",BASE,edit(endpoint="opened-file")),
        ("status",BASE,edit(status="green")),
        ("unknown-payload",BASE,edit(status="not-run")),
        ("evidence-identity",BASE,edit(evidence_id=GOOD[1].evidence_id)),
        ("window",BASE,edit(at=CUTOVER-1)),
        ("window",BASE,edit(at=STOP)),
        ("value-type",BASE,edit(value="OK")),
        ("readback-format",BASE,edit(value=(True,"roundtrip-ok"))),
        ("result-contradiction",BASE,edit(status="fail")),
        ("schema-readback-conflict",replace(BASE,observed_schema=3),GOOD),
        ("replay-denominator",BASE,GOOD[:2]+(receipt("old_failure_replay","fail",(6,4,3)),)+GOOD[3:]),
        ("numeric-format",BASE,GOOD[:3]+(receipt("application_endpoint","pass",(True,14)),)+GOOD[4:]),
    )

def grid():
    n=0
    for pattern in itertools.product(STATES,repeat=len(SCOPES)):
        for policy in ("narrow-ok","full-only"):
            d,_,_=rating(dict(zip(SCOPES,pattern)),policy)
            eligible=d.endswith("ELIGIBLE")
            predicted=(all(v=="pass" for v in pattern) if policy=="full-only" else
                       all(v=="pass" for v in pattern[:4]) and all(v!="fail" for v in pattern[4:]))
            must(eligible==predicted,"wrong-paper-eligibility")
            if eligible:
                must((d=="FULL-PAPER-ELIGIBLE")==all(v=="pass" for v in pattern),"wrong-scope")
            n+=1
    return n

def report():
    sc=scenario()
    expected={
        "old_bundle_full":"FULL-PAPER-ELIGIBLE",
        "capable_only_on_paper":"RESTRICTED-PAPER-ELIGIBLE",
        "full_only_policy":"HOLD-SCOPE-POLICY",
        "durable_effect_missing":"HOLD-KNOWN-FAILURE",
        "required_replay_unknown":"HOLD-REQUIRED-UNKNOWN",
        "image_old_configuration_new":"HOLD-IDENTITY-OR-COMPATIBILITY",
        "old_reader_new_state":"HOLD-IDENTITY-OR-COMPATIBILITY",
        "known_regression_with_unknowns":"HOLD-KNOWN-FAILURE",
    }
    must({k:v["decision"] for k,v in sc.items()}==expected,"scenario-regression")
    must(validate(BASE,reversed(GOOD))==sc["old_bundle_full"],"order-sensitive")
    errors=[]
    for code,candidate,rows in negatives():
        try:
            validate(candidate,rows)
        except Reject as exc:
            must(str(exc)==code,"wrong-rejection")
            errors.append(code)
        else:
            raise Reject("negative-accepted")
    return {"schema":"lv099.rollback.v1","incident":INCIDENT,"epoch":EPOCH,
            "bundle_fields":MATERIAL,"required":sorted(REQUIRED),"window":[CUTOVER,STOP],
            "scenarios":sc,"negative_cases":errors,"finite_policy_checks":grid()}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: rollback.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
