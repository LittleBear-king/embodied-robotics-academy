"""Deterministic rational SGD ledger. Each target uses loss (w-y)^2/2."""
from fractions import Fraction as F
import json

def run(w, ys, capacity, lr=F(1,10), policy="actual", incoming=()):
    if capacity <= 0 or len(incoming)>=capacity or policy not in {"actual","fixed","drop","carry"}:
        raise ValueError("contract")
    values=list(incoming)+list(ys)
    w=F(w); rows=[]; pending=[]
    for i in range(0,len(values),capacity):
        batch=values[i:i+capacity]; n=len(batch); tail=n<capacity
        grad=sum((w-F(y) for y in batch),F(0))
        denominator=capacity if policy=="fixed" else n
        status=policy if tail and policy in {"drop","carry"} else "update"
        before=w
        if status=="update": w-=lr*grad/denominator
        elif status=="carry": pending=batch
        rows.append(dict(count=n,denominator=denominator if status=="update" else None,
            lr=str(lr),before=str(before),after=str(w),grad_sum=str(grad),status=status))
    return w,rows,pending

if __name__=="__main__":
    print(json.dumps({p:run(0,[0,0,0,0,4],4,policy=p)[1:]
                     for p in ("actual","fixed","drop","carry")},indent=2))
