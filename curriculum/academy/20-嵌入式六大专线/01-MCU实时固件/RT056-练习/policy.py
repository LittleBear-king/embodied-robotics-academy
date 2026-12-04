"""Paper classification and candidate-time evidence only. Never retries or contacts anything."""
from itertools import product
import sys


def policy(receipt, same_intent, remaining, now, earliest, deadline, cost):
    if receipt != "busy-no-admission":
        return {"failed-confirmed":"report-fault",
                "accepted":"track-original",
                "unknown":"verify-original",
                "busy-ambiguous":"verify-original"}[receipt],None
    if not same_intent:
        return "new-intent-review",None
    if remaining == 0:
        return "budget-exhausted",None
    start=max(now,earliest)
    if start+cost > deadline:
        return "deadline-exhausted",None
    return "retry-candidate",start


def oracle(receipt, same, remaining, now, earliest, deadline, cost):
    if receipt == "failed-confirmed":
        return "report-fault",None
    if receipt == "accepted":
        return "track-original",None
    if receipt in ("unknown","busy-ambiguous"):
        return "verify-original",None
    valid_times=[t for t in range(deadline+1)
                 if t>=now and t>=earliest and t+cost<=deadline]
    candidates=((not same,"new-intent-review"),
                (remaining<1,"budget-exhausted"),
                (not valid_times,"deadline-exhausted"))
    for blocked,result in candidates:
        if blocked:
            return result,None
    return "retry-candidate",valid_times[0]


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    busy="busy-no-admission"
    anchors=[
        ((busy,True,1,2,3,5,2),("retry-candidate",3)),
        ((busy,True,1,2,4,5,2),("deadline-exhausted",None)),
        ((busy,True,0,2,3,5,2),("budget-exhausted",None)),
        ((busy,False,1,2,3,5,2),("new-intent-review",None)),
        (("busy-ambiguous",True,1,2,3,5,2),("verify-original",None)),
        (("failed-confirmed",True,1,2,3,5,2),("report-fault",None)),
        (("accepted",True,1,2,3,5,2),("track-original",None)),
        (("unknown",True,1,2,3,5,2),("verify-original",None)),
    ]
    for arg,want in anchors:
        check(policy(*arg),want)
        check(oracle(*arg),want)
    n=0
    for a in product((busy,"busy-ambiguous","accepted","unknown","failed-confirmed"),
                     (False,True),range(3),range(5),range(5),range(7),range(1,4)):
        check(policy(*a),oracle(*a))
        n+=1
    print(f"{len(anchors)} fixed cases; {n} independent comparisons")
    if "report" in sys.argv:
        for _,out in anchors:
            print(*out)


if __name__=="__main__":
    main()
