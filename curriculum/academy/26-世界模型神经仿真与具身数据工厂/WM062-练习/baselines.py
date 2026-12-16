from fractions import Fraction as F
import numpy as np

# Name: visible x[-1], visible x[0], declared nominal acceleration, frozen test labels.
TASKS={
    "still_with_noisy_previous":(1,2,1,(2,2,2,2)),
    "constant_velocity":(0,2,1,(4,6,8,10)),
    "matched_nominal_accel":(0,2,1,(5,9,14,20)),
}
TRUTH={
    "still_with_noisy_previous":((0,0,0,0),(1,2,3,4),(2,5,9,14)),
    "constant_velocity":((2,4,6,8),(0,0,0,0),(1,3,6,10)),
    "matched_nominal_accel":((3,7,12,18),(1,3,6,10),(0,0,0,0)),
}
NAMES=("hold","cv","nominal")

def ensure(ok,message):
    if not ok: raise RuntimeError(message)

def rect(base,truth):
    return tuple(abs(k-v) for k,v in zip(base,truth,strict=True))

def integer_track(kind,xprev,x0,a):
    x=x0
    v=x0-xprev
    result=[]
    for _ in range(4):
        if kind=="nominal": v+=a
        if kind!="hold": x+=v
        result.append(x)
    return result

def vectorized(xprev,x0,a):
    n=np.arange(1,5,dtype=np.int64)
    cv=x0+n*(x0-xprev)
    return np.stack((np.full(4,x0),cv,cv+a*n*(n+1)//2))

def main():
    for title,(p,x,a,future) in TASKS.items():
        raw=vectorized(p,x,a)
        for j,name in enumerate(NAMES):
            ensure(tuple(raw[j])==tuple(integer_track(name,p,x,a)),"independent arithmetic")
        err=np.abs(raw-np.asarray(future))
        np.testing.assert_array_equal(err,np.asarray(TRUTH[title]))
        ensure(tuple(rect(row,future) for row in raw)==TRUTH[title],"paper error")
        mae=[str(F(int(row.sum()),len(row))) for row in err]
        print(title,"abs_errors=",err.tolist(),"mae=",mae)
    cv=TRUTH["constant_velocity"][1]
    probe=TRUTH["constant_velocity"][0] # illustrative candidate, not trained
    ensure(sum(probe)>sum(cv)==0,"must retain stronger constant-velocity baseline")
    print("gate: illustrative learned-slot persistence worse than CV; retain CV")
    print("frozen fictional position tests; no training, GPU or hardware")

if __name__=="__main__":
    main()
