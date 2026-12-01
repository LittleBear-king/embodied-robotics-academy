"""Offline one-dimensional time-offset audit; times in seconds, no devices."""
from bisect import bisect_left
from math import exp, sin, tau, sqrt
from statistics import fmean
import argparse
import json

def samples(start,stop,step,variation):
    x=start
    ans=[]
    while x<=stop:
        ans.append(x)
        x+=step*(1+variation*sin(1.93*len(ans)))
    return ans

def signal(case,t):
    if case=="static":
        return 1.25
    if case=="periodic":
        return sin(tau*t/.16)
    return (1.3*exp(-((t-.78)/.09)**2)
        -.63*exp(-((t-1.19)/.13)**2)
        +.85*exp(-((t-1.56)/.08)**2)
        +.15*sin(tau*.61*t))

def fixture(case,delta,phase=0.):
    a=samples(.15+phase,2.10,.014,.085)
    b=samples(-.15+phase,2.44,.010,.110)
    return (a,[signal(case,t) for t in a],
            [t+delta for t in b],[signal(case,t) for t in b])

def interpolate(t,y,q):
    i=bisect_left(t,q)
    if i<len(t) and t[i]==q:
        return y[i]
    if i==0 or i==len(t):
        raise ValueError("candidate leaves valid overlap")
    frac=(q-t[i-1])/(t[i]-t[i-1])
    return y[i-1] + frac*(y[i]-y[i-1])

def profile(a,ya,b,yb,limit=.32):
    if min(len(a),len(b))<2 or len(a)!=len(ya) or len(b)!=len(yb):
        return {"status":"insufficient_samples"}
    if any(u>=v for ts in (a,b) for u,v in zip(ts,ts[1:])):
        return {"status":"nonmonotone_clock"}
    # Use the SAME A observations across all candidates.
    ix=[i for i,t in enumerate(a) if b[0]<=t-limit and t+limit<=b[-1]]
    if len(ix)<40 or a[ix[-1]]-a[ix[0]]<.6:
        return {"status":"insufficient_fixed_overlap","samples":len(ix)}
    va=[ya[i] for i in ix]
    center=fmean(va)
    power=fmean((v-center)**2 for v in va)
    derivative_rms=sqrt(fmean(((ya[j]-ya[i])/(a[j]-a[i]))**2 for i,j in zip(ix,ix[1:])))
    info={"samples":len(ix),"signal_variance":power,"a_derivative_rms_per_s":derivative_rms}
    if power<1e-8 or derivative_rms<.001:
        return {**info,"status":"no_temporal_excitation"}
    def cost(d):
        return fmean((ya[i]-interpolate(b,yb,a[i]+d))**2 for i in ix)/power
    step=.002
    k=round(limit/step)
    grid=[(i*step,cost(i*step)) for i in range(-k,k+1)]
    minima=[(d,c) for i,(d,c) in enumerate(grid)
            if (i==0 or c<=grid[i-1][1]) and (i==len(grid)-1 or c<=grid[i+1][1])]
    minima.sort(key=lambda x:x[1])
    d0,val=minima[0]
    near=[(d,c) for d,c in minima if c<=val+.003]
    info.update(coarse_profile=grid, grid_minima=[{"shift_s":d,"normalized_mse":c} for d,c in minima],
                comparable_minima=len(near))
    if len(near)>1:
        return {**info,"status":"ambiguous_multiple_minima"}
    if abs(d0)>=limit-step*.5:
        return {**info,"status":"search_boundary"}
    best,score=min(((d0+i*.0001,cost(d0+i*.0001)) for i in range(-20,21)),key=lambda x:x[1])
    if score>.025:
        return {**info,"status":"model_mismatch","best_normalized_mse":score}
    return {**info,"status":"estimated","b_minus_a_s":best,
            "best_normalized_mse":score,"wrong_sign_normalized_mse":cost(-best)}

def verify():
    result={}
    for tag,case,delta in [("distinct","excite",.073),
                           ("negative","excite",-.053),
                           ("static","static",.073),
                           ("periodic","periodic",.073),
                           ("outside","excite",.329)]:
        result[tag]=profile(*fixture(case,delta))
    d=result["distinct"]
    assert d["status"]=="estimated" and abs(d["b_minus_a_s"]-.073)<.0006
    assert d["wrong_sign_normalized_mse"]>.1
    assert abs(result["negative"]["b_minus_a_s"]+.053)<.0006
    assert result["static"]["status"]=="no_temporal_excitation"
    assert result["periodic"]["status"]=="ambiguous_multiple_minima"
    assert result["periodic"]["comparable_minima"]>=3
    assert result["outside"]["status"] in ("search_boundary","model_mismatch")
    a,va,b,vb=fixture("excite",.073,.003)
    training_offset=d["b_minus_a_s"]
    # Independent sample schedule; never used to fit training_offset.
    paired=[(t,y) for t,y in zip(a,va) if .45<t<1.85]
    e=lambda lag:sqrt(fmean((v-interpolate(b,vb,t+lag))**2 for t,v in paired))
    result["holdout"]={"aligned_rms":e(training_offset),"wrong_sign_rms":e(-training_offset),
                       "samples":len(paired)}
    assert e(training_offset)<.005 and e(-training_offset)>.2
    short=profile([0.,.1,.2],[0.,1.,0.],[.05,.15,.25],[0.,1.,0.])
    assert short["status"]=="insufficient_fixed_overlap"
    assert profile([0.,.1,.1],[0.,1.,0.],[.05,.15,.25],[0.,1.,0.])["status"]=="nonmonotone_clock"
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--json",action="store_true")
    args=p.parse_args()
    r=verify()
    if args.json:
        print(json.dumps(r,indent=2,allow_nan=False))
    else:
        print("PASS: signed bias, excitation, repeated minima, overlap and independent replay")
        for name,s in r.items():
            print(name,s.get("status","holdout"),
                  s.get("b_minus_a_s",s.get("aligned_rms","unpublished")),
                  "near minima:",s.get("comparable_minima","—"))
        print(r["holdout"])
