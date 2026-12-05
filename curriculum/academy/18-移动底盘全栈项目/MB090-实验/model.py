from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json

KEYS=("rule","cases","expected")
RULE="strict-paper-two-station"


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)


def fingerprint(obj):
    return sha256(canonical(obj).encode("ascii")).hexdigest()


def classify(rows):
    answer={}
    for key,h,d,a,b,c in rows:
        if key in answer or any(type(v) is not int or v<0 for v in (h,d)) or d==0:
            raise ValueError("invalid classroom id/window")
        if any(v is not None and (type(v) is not int or v<0) for v in (a,b,c)):
            raise ValueError("invalid classroom event time")
        if b is not None and (a is None or a>b):
            raise ValueError("invalid classroom station order")
        complete=b is not None and b<=h and b<d
        cancel=c is not None and c<=h and c<d
        if cancel and (not complete or c<=b):
            status="withdrawn"
        elif complete:
            status="complete"
        else:
            status="timeout" if h>=d else "pending"
        answer[key]=status
    return answer


def verify(package,runner=None):
    manifest,records=package["manifest"],package["records"]
    if set(manifest)!=set(KEYS) or set(records)!=set(manifest):
        return dict(accepted=False,cause="inventory mismatch",reports=None)
    if any(fingerprint(records[k])!=manifest[k] for k in KEYS):
        return dict(accepted=False,cause="fingerprint mismatch",reports=None)
    if records["rule"]!=RULE:
        return dict(accepted=False,cause="unsupported rule",reports=None)
    runs=[]
    for ordinal,names in enumerate((KEYS,KEYS[::-1],tuple(sorted(KEYS)))):
        empty={}
        for name in names:
            empty[name]=deepcopy(records[name])
        # No reference-answer object is passed to the classifier.
        try:
            outcome=classify(empty["cases"]) if runner is None else runner(empty["cases"],ordinal)
        except ValueError:
            return dict(accepted=False,cause="invalid classroom task",reports=None)
        runs.append(outcome)
    stable=len({canonical(r) for r in runs})==1
    match=all(r==records["expected"] for r in runs)
    return dict(accepted=stable and match,cause="pass" if stable and match else
                "not repeated" if not stable else "reference mismatch",
                repeated=stable,reference_match=match,reports=runs)


if __name__=="__main__":
    card=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(verify(card),sort_keys=True))
