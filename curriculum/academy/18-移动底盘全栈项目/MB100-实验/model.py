"""Paper assessment only; no hardware, network, or production permission."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

VALID = {"pass","fail","unknown"}

def digest_check(data,expected):
    if sha256(data).hexdigest() != expected:
        raise ValueError("frozen synthetic input digest mismatch")
    return data

def fixture():
    root = Path(__file__).parent
    data = (root/"cases.json").read_bytes()
    expected = (root/"cases.sha256").read_text(encoding="ascii").strip()
    return json.loads(digest_check(data,expected))

def overall(states):
    if len(states) != 3 or any(s not in VALID for s in states):
        raise ValueError("exactly three three-valued gates required")
    return "paper_fail" if "fail" in states else (
        "paper_pending" if "unknown" in states else "paper_pass")

def map_gate(row,p):
    identity,category,contract,witness = row
    if not identity or category is None or contract is None:
        return "unknown","map_identity_or_contract_missing"
    if (category,contract) != (p["map_class"],p["representation"]):
        return "fail","map_contract_mismatch"
    if witness is None:
        return "unknown","map_witness_missing"
    if witness != identity:
        return "fail","map_witness_mismatch"
    return "pass","paper_map_witness_bound"

def calibration_gate(row,p):
    configuration,frame,unit,residual = row
    if any(v is None for v in (configuration,frame,unit)):
        return "unknown","calibration_binding_missing"
    if (configuration,frame,unit) != (p["configuration"],p["frame"],p["unit"]):
        return "fail","calibration_binding_mismatch"
    if residual is None or (isinstance(residual,(list,tuple)) and len(residual) < 2):
        return "unknown","residual_missing"
    if (not isinstance(residual,(list,tuple)) or len(residual)!=2 or
        any(type(x) is not int for x in residual)):
        raise ValueError("integer paper residual required")
    if max(map(abs,residual)) > p["limit"]:
        return "fail","paper_residual_exceeds_limit"
    return "pass","paper_residual_within_limit"

def fault_gate(row,era):
    evidence_era,label = row
    if evidence_era is None:
        return "unknown","fault_binding_missing"
    if evidence_era != era:
        return "fail","fault_evidence_mismatch"
    if label == "unknown":
        return "unknown","fault_class_not_confirmed"
    if label == "confirmed_failure":
        return "fail","confirmed_paper_fault"
    if label == "expected":
        return "pass","expected_paper_termination"
    raise ValueError("undefined fault label")

def report(doc):
    p = doc["policy"]
    if type(p["limit"]) is not int or p["limit"] < 0 or not doc["cases"]:
        raise ValueError("invalid paper review policy")
    seen, rows = set(), []
    for name,era,m,c,f in doc["cases"]:
        if not name or not era or name in seen:
            raise ValueError("invalid case identity")
        seen.add(name)
        gates = {"map":map_gate(m,p),"calibration":calibration_gate(c,p),"fault":fault_gate(f,era)}
        rows.append({"case":name,"gates":gates,
                     "decision":overall(tuple(item[0] for item in gates.values())),
                     "real_release":"not_authorized_by_classroom"})
    return {"cases":rows,"counts":dict(Counter(r["decision"] for r in rows))}

if __name__ == "__main__":
    print(json.dumps(report(fixture()),sort_keys=True,indent=2))
