"""Exact illustrative scenario ledger; no physical measurement or limits."""
from fractions import Fraction as F
def account(hour_ms,segments):
    if type(hour_ms) is not int or hour_ms<=0 or not segments: raise ValueError("window")
    if any(type(t) is not int or type(power) is not int or t<=0 or power<0 for t,power in segments):
        raise ValueError("segment")
    if sum(t for t,_ in segments)!=hour_ms: raise ValueError("incomplete window")
    q=sum(t*p for t,p in segments)
    return q,F(q,hour_ms)
if __name__=="__main__":
    samples={
      "idle_case": [(990,1),(10,21)],
      "nominal_case": [(930,1),(70,21)],
      "retry_case": [(750,1),(250,21)],
      "mixed_peak_case": [(980,1),(20,61)],
    }
    got={k:account(1000,v) for k,v in samples.items()}
    assert got=={"idle_case":(1200,F(6,5)),
       "nominal_case":(2400,F(12,5)),
       "retry_case":(6000,6), "mixed_peak_case":(2200,F(11,5))}
    assert max(got,key=lambda k:got[k][0])=="retry_case"
    assert max(samples,key=lambda k:max(p for _,p in samples[k]))=="mixed_peak_case"
    for w,ss in [(0,[(1,1)]),(1000,[(980,3)]),(1000,[(1000,-1)]),(1000,[]),(1000,[(True,9),(999,9)])]:
        try: account(w,ss)
        except ValueError: pass
        else: raise AssertionError("incomplete or invalid scenario")
    print(got)
