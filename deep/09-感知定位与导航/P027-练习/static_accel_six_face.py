"""Synthetic accelerometer static calibration; f_body labels are independently known."""
import argparse
import json
import numpy as np

G = 9.80665
BIAS = np.array([.12,-.073,.21])
GAIN = np.array([1.034,.973,1.016])


def rotation(a,b,c):
    x,y,z=np.radians([a,b,c])
    cx,cy,cz=np.cos([x,y,z]); sx,sy,sz=np.sin([x,y,z])
    rx=np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
    ry=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
    rz=np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])
    return rz@ry@rx


R=rotation(6,-9,13)  # sensor_from_body
M=np.diag(GAIN)@R
SIX=np.vstack((np.eye(3),-np.eye(3)))*G
u=np.array([[1.,2,3],[-3.,.5,1],[.4,-1,2],[-2,1,-1],[1,-1,-2]])
HOLD=G*u/np.linalg.norm(u,axis=1)[:,None]


def fixture(points,m,bias,seed,noisy):
    samples=np.broadcast_to(points@m.T+bias,(32,len(points),3)).copy()
    if noisy:
        samples+=np.random.default_rng(seed).normal(0,.012,samples.shape)
    return samples.mean(axis=0)


def fit_labeled(x,y):
    a=np.column_stack((x,np.ones(len(x))))
    p,_,rank,_=np.linalg.lstsq(a,y,rcond=None)
    return (p[:3].T,p[3]) if rank==4 else None


def opposite_pairs(y):
    midpoint=(y[:3]+y[3:])/2
    return ((y[:3]-y[3:])/(2*G)).T, midpoint.mean(axis=0), midpoint


def separate(m):
    d=np.linalg.norm(m,axis=1)
    if any(d<1e-10):
        return {"status":"zero_gain_direction"}
    q=m/d[:,None]
    if np.linalg.det(q)<=0:
        return {"status":"left_handed_or_singular"}
    defect=float(np.linalg.norm(q@q.T-np.eye(3)))
    if defect>.015:
        return {"status":"cross_axis_model_mismatch","row_orthogonality_F":defect}
    u,sv,vt=np.linalg.svd(q)
    r=u@vt
    return {"status":"proper_rotation_and_gains","row_orthogonality_F":defect,
            "gain":d,"rotation":r,"composed":np.diag(d)@r}


def body_estimates(m,b,y):
    return np.linalg.solve(m,(y-b).T).T


def metrics(truth,fitted):
    e=fitted-truth
    unit=truth/np.linalg.norm(truth,axis=1)[:,None]
    axial=np.sum(unit*e,axis=1)
    off=e-axial[:,None]*unit
    rms=lambda x:float(np.sqrt(np.mean(x*x)))
    return {"points":len(e),"radial_rms_m_s2":rms(axial),
            "off_axis_rms_m_s2":rms(np.linalg.norm(off,axis=1)),
            "total_rms_m_s2":rms(np.linalg.norm(e,axis=1)),
            "norm_error_rms_m_s2":rms(np.linalg.norm(fitted,axis=1)-G)}


def verify():
    exact=fixture(SIX,M,BIAS,2701,False)
    m,b,_=opposite_pairs(exact)
    assert np.allclose(m,M,atol=1e-13) and np.allclose(b,BIAS,atol=1e-13)
    y=fixture(SIX,M,BIAS,2701,True)
    raw_hold=fixture(HOLD,M,BIAS,2741,True)
    m,b,mids=opposite_pairs(y)
    generic=fit_labeled(SIX,y)
    assert np.allclose(generic[0],m) and np.allclose(generic[1],b)
    d=separate(m)
    assert d["status"]=="proper_rotation_and_gains"
    assert np.max(np.abs(d["gain"]-GAIN))<.001
    assert np.max(np.abs(d["rotation"]-R))<.001
    assert np.max(np.abs(b-BIAS))<.006
    fitted={
        "bias_only":body_estimates(np.eye(3),b,raw_hold),
        "bias_scale_no_rotation":body_estimates(np.diag(d["gain"]),b,raw_hold),
        "full_body_calibration":body_estimates(d["composed"],b,raw_hold),
    }
    score={k:metrics(HOLD,v) for k,v in fitted.items()}
    assert score["full_body_calibration"]["off_axis_rms_m_s2"]<.01
    assert score["bias_scale_no_rotation"]["off_axis_rms_m_s2"]>1.
    assert score["bias_scale_no_rotation"]["norm_error_rms_m_s2"]<.01
    changed=rotation(0,0,40)
    alternative=body_estimates(d["composed"]@changed.T,b,raw_hold)
    assert np.allclose(np.linalg.norm(alternative,axis=1),
                       np.linalg.norm(fitted["full_body_calibration"],axis=1))
    assert metrics(HOLD,alternative)["off_axis_rms_m_s2"]>2.
    # Co-planar reference set lacks one model column even with repeated samples.
    coplanar=SIX[[0,1,3,4,0,1]]
    assert fit_labeled(coplanar,fixture(coplanar,M,BIAS,21,False)) is None
    shear=np.array([[1.,.09,0],[0,1,0],[0,0,1.]])
    sheared=fixture(SIX,shear@M,BIAS,22,False)
    bad=separate(fit_labeled(SIX,sheared)[0])
    assert bad["status"]=="cross_axis_model_mismatch"
    mirrored_raw=fixture(SIX,np.diag([-1.,1.,1.])@M,BIAS,23,False)
    mirrored=separate(fit_labeled(SIX,mirrored_raw)[0])
    assert mirrored["status"]=="left_handed_or_singular"
    return {"axis_models_heldout":score,"gain":d["gain"].tolist(),
            "bias_m_s2":b.tolist(),"rotation_sensor_from_body":d["rotation"].tolist(),
            "pair_midpoints_m_s2":mids.tolist(),"row_orthogonality_F":d["row_orthogonality_F"],
            "magnitude_only_wrong_orientation":metrics(HOLD,alternative),
            "coplanar_rejected":True,"shear":bad,"mirror":mirrored}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--json",action="store_true")
    args=p.parse_args()
    r=verify()
    if args.json:
        print(json.dumps(r,indent=2,allow_nan=False))
    else:
        print("PASS: six-axis recovery, oblique holdout, direction ambiguity, rank and mis-modeling")
        for k,v in r["axis_models_heldout"].items():
            print(k,{s:round(n,5) for s,n in v.items()})
        print("norm-only wrong orientation",r["magnitude_only_wrong_orientation"])
        print(r["shear"],r["mirror"],"coplanar rejected:",r["coplanar_rejected"])
