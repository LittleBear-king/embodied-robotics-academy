"""Static review of synthetic verifier receipts; never signs or verifies cryptography."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def check(p, selected, receipt):
    if selected not in p["allowed"]:
        return "deny:unapproved_release"
    if receipt is None:
        return "unproven:missing_receipt"
    if type(receipt["verified"]) is not bool or type(receipt["tick"]) is not int:
        raise ValueError("invalid receipt")
    if not receipt["verified"]:
        return "deny:verification_failed"
    if receipt["subject"] != selected:
        return "deny:subject"
    for k in ("platform","signer","issuer","root"):
        if p[k] != receipt[k]:
            return "deny:"+k
    if not p["start"] <= receipt["tick"] < p["end"]:
        return "deny:time"
    return "paper_pass"

def recovery(p, selected, receipt, backup, backup_receipt):
    first = check(p,selected,receipt)
    if first == "paper_pass":
        return first,"not_needed"
    if selected == backup:
        return first,"recovery_unproven"
    return first,"paper_recovery" if check(p,backup,backup_receipt)=="paper_pass" else "recovery_unproven"

if __name__=="__main__":
    d=load()
    p=d["policy"]
    c,b=[d["receipts"][s] for s in ("current","baseline")]
    for name,r in (("baseline_check",c),("missing",None),("other_subject",b),
                   ("wrong_signer",dict(c,signer="other")),("cutoff",dict(c,tick=20))):
        print(name,*recovery(p,"current",r,"baseline",b))
    print("real_signatures_and_deployment=NOT_RUN")
