"""Pure synthetic sampled signals; not an interrupt handler or hardware driver."""
MODES={"rising","falling","high","low"}
def inspect(samples, mode, active, stable, events):
    if mode not in MODES or type(active) is not int or active not in (0,1) or len(samples)<2:
        raise ValueError("signal contract")
    if type(stable) is not int or stable<1 or any(type(x) is not int or x not in (0,1) for x in samples):
        raise ValueError("bad sample or dwell")
    if any(type(j) is not int or not 1<=j<len(samples) for j in events):
        raise ValueError("invalid reference event")
    hits=[]
    for i,(a,b) in enumerate(zip(samples,samples[1:]),1):
        match=(a==0 and b==1) if mode=="rising" else ((a==1 and b==0) if mode=="falling" else b==int(mode=="high"))
        if not match: continue
        supported=i+stable<=len(samples) and all(x==active for x in samples[i:i+stable])
        status=("VALID" if i in events else "FALSE_WAKE") if supported else "UNCONFIRMED"
        hits.append((i,status))
    return hits
if __name__=="__main__":
    s=[1,0,1,0,0,1]
    assert inspect(s,"falling",0,2,{3})==[(1,"UNCONFIRMED"),(3,"VALID")]
    assert inspect(s,"rising",0,2,{3})==[(2,"UNCONFIRMED"),(5,"UNCONFIRMED")]
    assert inspect([1,0,0,1],"falling",0,2,set())==[(1,"FALSE_WAKE")]
    assert inspect([0,0,0,1],"falling",0,1,set())==[]
    assert inspect([0,0,0,1],"low",0,1,{1})==[(1,"VALID"),(2,"FALSE_WAKE")]
    assert inspect([1,0],"falling",0,2,{1})==[(1,"UNCONFIRMED")]
    for x in [([1,True],"falling",0,1,set()), (s,"any",0,1,set()), (s,"falling",0,0,set()), (s,"falling",0,1,{10})]:
        try: inspect(*x)
        except ValueError: pass
        else: raise AssertionError("invalid data")
    print(inspect(s,"falling",0,2,{3}))
