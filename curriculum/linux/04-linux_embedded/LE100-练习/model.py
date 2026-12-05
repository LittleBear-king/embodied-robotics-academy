from pathlib import Path
import hashlib
import json

ROLES = {"inventory":"producer","replay":"reviewer","oracle":"reviewer",
         "delivery":"producer","receipt":"reviewer","risk":"owner"}
RISK_BOUNDARY = ("board-recovery-unmeasured","data-return-unmeasured","actual-release-not-run")


def marks(rows):
    if type(rows) is not list:
        raise ValueError("cards schema")
    mask = dict.fromkeys(ROLES,0)
    excluded = []
    for i, row in enumerate(rows):
        if type(row) is not list or len(row) != 4:
            raise ValueError("evidence schema")
        stage, rev, role, choice = row
        if (type(stage) is not str or stage not in ROLES or rev not in ("R1","R2")
                or role not in ("producer","reviewer","owner") or choice not in ("yes","no")):
            raise ValueError("field schema")
        reason = []
        if rev != "R1":
            reason.append("different-revision")
        if role != ROLES[stage]:
            reason.append("wrong-role")
        if reason:
            excluded.append([i,reason])
        else:
            mask[stage] |= 1 if choice=="yes" else 2
    by_stage = {k:("missing","supported","refuted","conflict")[v] for k,v in mask.items()}
    states = set(by_stage.values())
    overall = ("conflict" if "conflict" in states else "blocked" if "refuted" in states else
               "pending" if "missing" in states else "paper-archive-ready")
    return {"decision":overall,"stages":by_stage,"excluded":excluded,
            "residual_risks":list(RISK_BOUNDARY),"actual_release":"not-run","permits_real_action":False}


def inventory_ok(base):
    expected_names = ("cases.json","model.py")
    spec = json.loads((base/"evidence_manifest.json").read_text(encoding="utf-8"))
    if type(spec) is not dict or set(spec) != set(expected_names):
        return False
    return all(hashlib.sha256((base/name).read_bytes()).hexdigest() == spec[name] for name in expected_names)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    if not inventory_ok(root):
        raise SystemExit("inventory mismatch")
    rows = json.loads((root/"cases.json").read_text(encoding="utf-8"))
    print(json.dumps([marks(c) for c in rows],sort_keys=True,indent=2))
