from itertools import product

NAMES=("identity","time","geometry","visual","depth","trace")
USES={
    "preview": ("identity","time","visual"),
    "labels": ("identity","time","geometry","visual","trace"),
    "depth-study": NAMES,
}
STATES=("pass","fail","unknown","na","conflict")
MASK={"pass":0,"fail":1,"unknown":2,"na":4,"conflict":8}
OUT={0:"conditionally-eligible",1:"blocked",2:"pending",3:"blocked",
     4:"pending",5:"blocked",6:"pending",7:"blocked",
     8:"escalate",9:"escalate",10:"escalate",11:"escalate",
     12:"escalate",13:"escalate",14:"escalate",15:"escalate"}

def classify(uses, rows):
    flagged=tuple((name,rows[name]) for name in uses if rows[name]!="pass")
    flags={s for _,s in flagged}
    result=("escalate" if "conflict" in flags else "blocked" if "fail" in flags
            else "pending" if flags else "conditionally-eligible")
    return result,flagged

def oracle(uses,rows):
    code=0
    for name,state in rows.items():
        if name in uses:
            code |= MASK[state]
    return OUT[code],tuple((name,rows[name]) for name in uses if MASK[rows[name]])

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    ok=dict.fromkeys(NAMES,"pass")
    a=dict(ok,depth="na",geometry="unknown")
    b=dict(ok,time="fail",visual="unknown",trace="conflict",depth="na")
    need(classify(USES["preview"],a),("conditionally-eligible",()))
    need(classify(USES["labels"],a),("pending",(("geometry","unknown"),)))
    need(classify(USES["depth-study"],a),("pending",(("geometry","unknown"),("depth","na"))))
    need(classify(USES["preview"],b),("blocked",(("time","fail"),("visual","unknown"))))
    need(classify(USES["labels"],b),("escalate",(("time","fail"),("visual","unknown"),("trace","conflict"))))
    need(classify(USES["depth-study"],ok),("conditionally-eligible",()))
    n=0
    for seq in product(STATES,repeat=len(NAMES)):
        rows=dict(zip(NAMES,seq))
        for use in USES.values():
            need(classify(use,rows),oracle(use,rows))
            n+=1
    need(n,46875)
    print("6 anchors; 46875 role/status cases: gate == independent bitmask")
    print("scope-specific; fail, unknown, na and conflict remain distinct; no actual release")

if __name__=="__main__":
    main()
