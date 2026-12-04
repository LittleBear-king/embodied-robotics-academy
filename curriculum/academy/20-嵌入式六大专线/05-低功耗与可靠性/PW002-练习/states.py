"""Synthetic state timeline; no device, power operations or dependencies."""
from fractions import Fraction
NEXT={"sleep":{"warm"},"warm":{"sample","fault"},"sample":{"compute","fault"},"compute":{"commit","fault"},
      "fault":{"warm","sleep"},"commit":{"sleep","fault"}}
UA={"sleep":20,"warm":2000,"sample":5000,"compute":7000,"commit":10000,"fault":1000}
def ledger(rows,end):
    cursor=0
    previous=None
    q=0
    totals={}
    for state,start,stop in rows:
        if state not in NEXT or type(start) is not int or type(stop) is not int:
            raise ValueError("malformed")
        if start!=cursor or stop<=start or (previous is None and state!="sleep"):
            raise ValueError("timeline")
        if previous is not None and state not in NEXT[previous]:
            raise ValueError("transition")
        totals[state]=totals.get(state,0)+stop-start
        q+=UA[state]*(stop-start)
        cursor,previous=stop,state
    if type(end) is not int or cursor!=end or end<=0 or previous!="sleep":
        raise ValueError("incomplete window")
    return q,Fraction(q,end),totals
if __name__=="__main__":
    base=[("sleep",0,900),("warm",900,920),("sample",920,945),("compute",945,950),
          ("commit",950,970),("sleep",970,1000)]
    q,avg,t=ledger(base,1000)
    assert (q,avg)==(418600,Fraction(2093,5))
    assert sum(t.values())==1000
    retry=[("sleep",0,870),("warm",870,890),("sample",890,905),
           ("fault",905,910),("warm",910,930),("sample",930,955),("compute",955,960),
           ("commit",960,980),("sleep",980,1000)]
    qr,ar,tr=ledger(retry,1000)
    assert (qr,ar)==(537800,Fraction(2689,5))
    for rows,end in [(base[:2]+base[3:],1000),(base,1100),
         (base[:-1],970),(base[:2]+[("sleep",920,1000)],1000),
         ([("sleep",0,900),("warm",890,920)]+base[2:],1000)]:
        try: ledger(rows,end)
        except ValueError: pass
        else: raise AssertionError("invalid observation admitted")
    print(q,avg,qr,ar)
