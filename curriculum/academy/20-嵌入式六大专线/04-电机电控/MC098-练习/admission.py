"""Audit paper records only. Never grants operational authorization."""
from itertools import product

def review(model, identity, evidence, signed, veto):
    if veto:
        return "BLOCKED", "veto"
    if identity == "different":
        return "BLOCKED", "identity"
    if model != "pass":
        return "HOLD", "model"
    if identity != "same":
        return "HOLD", "identity"
    if evidence != "complete":
        return "HOLD", "evidence"
    if signed != "current":
        return "HOLD", "signature"
    return "PAPER_COMPLETE", "no_operation"

fixed = (
    (("pass","same","missing","missing",False), ("HOLD","evidence")),
    (("pass","same","complete","missing",False), ("HOLD","signature")),
    (("pass","same","complete","old",False), ("HOLD","signature")),
    (("pass","same","complete","current",False), ("PAPER_COMPLETE","no_operation")),
    (("pass","same","complete","current",True), ("BLOCKED","veto")),
    (("pass","different","complete","current",False), ("BLOCKED","identity")),
    (("pass","unknown","complete","current",False), ("HOLD","identity")),
    (("fail","same","complete","current",False), ("HOLD","model")),
)
def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
for values, wanted in fixed:
    actual=review(*values)
    check(actual,wanted)
    print(values, actual)

count=0
for case in product(("pass","fail","missing"),("same","different","unknown"),
                    ("complete","missing"),("current","old","missing"),(False,True)):
    m,i,e,s,v=case
    candidates=[
        (0,v,("BLOCKED","veto")), (1,i=="different",("BLOCKED","identity")),
        (2,m!="pass",("HOLD","model")), (3,i=="unknown",("HOLD","identity")),
        (4,e=="missing",("HOLD","evidence")), (5,s!="current",("HOLD","signature")),
        (6,True,("PAPER_COMPLETE","no_operation")),
    ]
    oracle=min((rank,result) for rank, applicable,result in candidates if applicable)[1]
    check(review(*case),oracle)
    count+=1
print(f"PASS {len(fixed)} fixed, {count} independent")
