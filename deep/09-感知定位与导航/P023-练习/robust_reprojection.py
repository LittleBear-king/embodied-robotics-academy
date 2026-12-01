"""A/B fit of synthetic translations using the same correspondences and weights."""
import argparse
import json
import numpy as np

F = np.array([528., 504.])
C = np.array([312., 237.])
T = np.array([.035, -.024, .21])
INIT = np.array([.01, .02, .28])
DELTA = 2.5


def project(x, t, focal=F, center=C):
    p=x+t
    if not (p[:,2]>.1).all():
        raise ValueError("outside synthetic positive-depth domain")
    return p[:,:2]/p[:,[2]]*focal+center


def jacobian(x,t,focal=F):
    p=x+t
    z=p[:,2]
    j=np.zeros((len(x),2,3))
    j[:,0,0]=focal[0]/z
    j[:,1,1]=focal[1]/z
    j[:,:,2]=-focal*p[:,:2]/z[:,None]**2
    return j


def fixture():
    train=np.array([(x*.075, y*.075, 1.+.09*((x+2*y)%4))
                    for y in range(-2,3) for x in range(-3,4)])
    hold=np.array([(x*.057+.014, y*.053+.009, .95+.14*((x-y)%3))
                   for y in range(-3,4,2) for x in range(-4,5,2)])
    rng=np.random.default_rng(2304)
    sig=np.ones((len(train),2))*[.45,.65]
    sig[::4]=[1.4,.70]
    clean=project(train,T)+rng.normal(size=sig.shape)*sig
    dirty=clean.copy()
    bad=np.array([1,4,10,15,22,29,30])
    dirty[bad]+=[23.,-16.]
    return train, hold, sig, clean, dirty, bad


def losses(q, delta):
    if delta is None:
        return .5*q*q, np.ones_like(q)
    large=q>delta
    weights=np.ones_like(q)
    weights[large]=delta/q[large]
    return np.where(large, delta*(q-.5*delta), .5*q*q), weights


def fit(x,obs,sig,delta, focal=F,center=C):
    t=INIT.copy()
    trace=[]
    def terms(at):
        residual=(project(x,at,focal,center)-obs)/sig
        q=np.linalg.norm(residual,axis=1)
        cost,w=losses(q,delta)
        return float(cost.sum()), w, residual
    reason="iteration_limit"
    for _ in range(80):
        cost,w,r=terms(t)
        trace.append(cost)
        jw=jacobian(x,t,focal)*(np.sqrt(w)[:,None,None]/sig[:,:,None])
        rw=r*np.sqrt(w)[:,None]
        step,_,rank,_=np.linalg.lstsq(jw.reshape(-1,3),-rw.ravel(),rcond=None)
        if rank<3:
            reason="rank_deficient"
            break
        if np.linalg.norm(step)<1e-11:
            reason="small_step"
            break
        for i in range(25):
            trial=t+step*2.**(-i)
            try:
                c,_,_=terms(trial)
            except ValueError:
                continue
            if c < cost:
                t=trial
                break
        else:
            reason="no_descending_step"
            break
    value,w,_=terms(t)
    return t, w, reason, trace+[value]


def metrics(uv):
    q=np.linalg.norm(uv,axis=1)
    return dict(count=len(q), rms_px=float(np.sqrt(np.mean(q*q))),
                p90_px=float(np.percentile(q,90)), max_px=float(max(q)),
                mean_signed_uv_px=np.mean(uv,axis=0).tolist())


def evaluate(result,x,obs,hold,bad):
    t,w,reason,trace=result
    e=project(x,t)-obs
    unseen=project(hold,t)-project(hold,T)
    # Fixed radius zones are defined by reference, not predictions.
    truth=project(hold,T)
    outer=np.linalg.norm((truth-C)/[130.,100.],axis=1)>=.72
    good=np.ones(len(x),dtype=bool); good[bad]=False
    return {"translation_m":t.tolist(), "translation_error_mm":float(1000*np.linalg.norm(t-T)),
            "training_all":metrics(e), "training_oracle_nominal":metrics(e[good]),
            "heldout_all":metrics(unseen), "heldout_center":metrics(unseen[~outer]),
            "heldout_outer":metrics(unseen[outer]), "reason":reason,
            "min_weight_on_nominal":float(w[good].min()),
            "max_weight_on_injected":float(w[bad].max()),"objective_trace":trace}


def verify():
    x,h,s,c,d,bad=fixture()
    a=fit(x,d,s,None); b=fit(x,d,s,DELTA)
    out={"squared":evaluate(a,x,d,h,bad),"huber":evaluate(b,x,d,h,bad)}
    av,bv=out["squared"],out["huber"]
    assert av["training_all"]["count"]==35 and bv["heldout_all"]["count"]==20
    assert bv["heldout_all"]["rms_px"]<.2*av["heldout_all"]["rms_px"]
    assert bv["training_all"]["rms_px"]>av["training_all"]["rms_px"]
    assert bv["translation_error_mm"]<.2*av["translation_error_mm"]
    assert bv["max_weight_on_injected"]<.3
    assert all(r["reason"] in ("small_step","no_descending_step") for r in out.values())
    assert all(np.max(np.diff(n["objective_trace"]))<=0 for n in out.values())
    # Scaling the whole pixel contract is valid only if both scale and sigma follow.
    scale=.5
    same=fit(x,d*scale,s*scale,DELTA,F*scale,C*scale)
    assert np.linalg.norm(same[0]-b[0])<1e-10
    assert np.max(np.abs(same[1]-b[1]))<1e-9
    # Test the two-coordinate projection block, including derivative vs axial depth.
    eps=1e-6
    fd=np.stack([(project(x,T+eps*a)-project(x,T-eps*a))/(2*eps)
                 for a in np.eye(3)],axis=2)
    assert np.max(np.abs(fd-jacobian(x,T)))<1e-6
    clean_scores={}
    for n,dt in (("squared",None),("huber",DELTA)):
        t,_,_,_=fit(x,c,s,dt)
        clean_scores[n]=metrics(project(h,t)-project(h,T))
    assert max(o["rms_px"] for o in clean_scores.values())<.7
    return {"contaminated":out, "clean_control":clean_scores, "pixel_contract_rescale":True,
            "analytic_jacobian_check":True}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--json",action="store_true")
    args=p.parse_args()
    r=verify()
    if args.json:
        print(json.dumps(r,indent=2,allow_nan=False))
    else:
        print("PASS: matched training, held-out test, clean control, units and Jacobian")
        for label,o in r["contaminated"].items():
            print(label, "train RMS",round(o["training_all"]["rms_px"],3),
                  "holdout RMS",round(o["heldout_all"]["rms_px"],3),
                  "outer P90",round(o["heldout_outer"]["p90_px"],3),
                  "mm error",round(o["translation_error_mm"],3),o["reason"])
        print("clean holdout RMS",{k:round(v["rms_px"],3) for k,v in r["clean_control"].items()})
