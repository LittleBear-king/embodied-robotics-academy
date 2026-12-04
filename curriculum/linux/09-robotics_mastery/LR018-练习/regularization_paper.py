import argparse
import itertools
import json
from fractions import Fraction as Q


def require(condition,label):
    if not condition:
        raise ValueError(label)


def fit(e,target,lmb,center=0):
    require(lmb>=0,"negative penalty")
    require(e!=0 or lmb>0,"undetermined weak direction")
    # Orthonormality is not assumed: p^2+q^2=(s^2+d^2)/2.
    s=(4+2*lmb*center)/(2+lmb)
    d=2*e*target/(2*e*e+lmb)
    return ((s+d)/2,(s-d)/2)


def originals(e,target,lmb,center):
    diagonal=1+e*e+lmb
    off=1-e*e
    rhs_p,rhs_q=2+e*target+lmb*center,2-e*target+lmb*center
    det=diagonal*diagonal-off*off
    return ((diagonal*rhs_p-off*rhs_q)/det,(diagonal*rhs_q-off*rhs_p)/det)


def metrics(e,target,x):
    p,q=x
    return ((p+q-2)**2+(e*(p-q)-target)**2,p*p+q*q)


def strings(x):
    return [str(n) for n in x]


def run():
    e=Q(1,10); lmb=Q(1,50)
    baseline=fit(e,Q(0),Q(0))
    noisy=fit(e,e,Q(0)); ridge=fit(e,e,lmb); prior=fit(e,e,lmb,1)
    require(baseline==(1,1) and noisy==(Q(3,2),Q(1,2)),"unregularized")
    require(ridge==(Q(501,404),Q(299,404)) and prior==(Q(5,4),Q(3,4)),"formula")
    rms,rnorm=metrics(e,e,ridge); ums,unorm=metrics(e,e,noisy)
    require(rms>ums and rnorm<unorm and rms+lmb*rnorm<ums+lmb*unorm,
            "competing terms")
    trials=0
    for epsilon,l,g in itertools.product((Q(1),Q(1,10),Q(1,100)),
            (Q(0),Q(1,100),Q(1,50),Q(1),Q(100)),range(-2,3)):
        measurement=epsilon*g
        require(fit(epsilon,measurement,l,0)==originals(epsilon,measurement,l,0),
                "direct normal equations")
        trials+=1
    rejects=0
    for args,tag in (((e,e,Q(-1)),"negative penalty"),
                     ((Q(0),Q(0),Q(0)),"undetermined weak direction")):
        try:
            fit(*args)
        except ValueError as exc:
            require(str(exc)==tag,"wrong rejection")
            rejects+=1
        else:
            raise ValueError("missing rejection")
    return {"unregularized":strings(noisy),"ridge":strings(ridge),"centered_prior":strings(prior),
            "ridge_data_sse":str(rms),"ordinary_data_sse":str(ums),
            "ridge_norm2":str(rnorm),"ordinary_norm2":str(unorm),
            "grid":trials,"rejects":rejects,"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
