"""Paper-only intake triage; never grants permission to apply power."""
REQUIRED={"shape", "case", "trace", "handling_note"}
VALUES={"PASS","FAIL","UNKNOWN","NOT_TESTABLE"}
def admit(records,power_eligible):
    if type(power_eligible) is not bool: raise ValueError("explicit boolean required")
    reasons={}
    for key in sorted(REQUIRED):
        value=records.get(key,"UNKNOWN")
        if value not in VALUES: raise ValueError(f"unknown status on {key}")
        if value!="PASS": reasons[key]=value
    if "FAIL" in reasons.values(): route="ISOLATE"
    elif reasons: route="HOLD"
    elif power_eligible: route="PAPER_PASS_FORWARD_FOR_SEPARATE_REVIEW"
    else: route="PAPER_PASS_NO_POWER"
    return route,reasons
if __name__=="__main__":
    all_green={x:"PASS" for x in REQUIRED}
    cases=[
      (all_green,False,"PAPER_PASS_NO_POWER"),
      (all_green,True,"PAPER_PASS_FORWARD_FOR_SEPARATE_REVIEW"),
      (dict(all_green,shape="FAIL"),False,"ISOLATE"),
      (dict(all_green,shape="UNKNOWN"),True,"HOLD"),
      (dict(all_green,case="NOT_TESTABLE"),False,"HOLD"),
      ({k:v for k,v in all_green.items() if k!="trace"},False,"HOLD"),
      (dict(all_green,case="FAIL",handling_note="UNKNOWN"),True,"ISOLATE"),
    ]
    for records,eligibility,expected in cases:
        before=records.copy()
        got,reasons=admit(records,eligibility)
        assert got==expected and records==before
        assert bool(reasons)==(got in ("HOLD","ISOLATE"))
        print(got,reasons)
    for r,b in [(dict(all_green,shape="any"),False),(all_green,None)]:
        try: admit(r,b)
        except ValueError: pass
        else: raise AssertionError("malformed record accepted")
