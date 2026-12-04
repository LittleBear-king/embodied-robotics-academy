"""Synthetic whole-day energy ledger, exact bookkeeping only."""
from fractions import Fraction
from csv import DictReader
from pathlib import Path
def ledger(rows):
    cursor=base=task=attempted=valid=0
    for phase,start,stop,b,t,n,v in rows:
        if not phase or any(type(x) is not int for x in (start,stop,b,t,n,v)):
            raise ValueError("malformed row")
        if start!=cursor or stop<=start or stop>24 or min(b,t,n,v)<0 or v>n:
            raise ValueError("invalid accounting window")
        cursor=stop
        base+=b;task+=t;attempted+=n;valid+=v
    if cursor!=24: raise ValueError("incomplete observation")
    return base,task,base+task,attempted,valid,Fraction(base+task,valid) if valid else None
if __name__=="__main__":
    with Path(__file__).with_name("day.tsv").open() as f:
        rows=[(r["phase"],*(int(r[k]) for k in ("start_h","end_h","base_units","task_units","attempted","valid")))
              for r in DictReader(f,delimiter="\t")]
    assert ledger(rows)==(910,590,1500,24,19,Fraction(1500,19))
    assert ledger([("off",0,24,17,0,0,0)])==(17,0,17,0,0,None)
    for bad in (rows[1:], rows[:-1], list(reversed(rows)),
                [("bad",0,24,0,1,1,2)],[("bad",0,24,0,-1,0,0)]):
        try: ledger(bad)
        except ValueError: pass
        else: raise AssertionError("malformed ledger accepted")
    print(ledger(rows))
