"""Equal-size synthetic calibration sets; no camera, image IO or network."""
import argparse
import json
from math import cos, sin, radians
import numpy as np

W, H = 640, 480
TRUE_K = np.array([[520., 0., 327.], [0., 500., 237.], [0., 0., 1.]])
PIXEL_SCALE = np.array([[1/320,0,-1], [0,1/320,-.75], [0,0,1]])
GRID = np.array([(.035*x, .035*y) for y in range(-3,4) for x in range(-4,5)])
FRONT = [
    (0,0,-14,-.12,-.08,.78), (0,0,-6,.08,-.11,.76),
    (0,0,0,.14,.08,.84), (0,0,8,-.14,.06,.73),
    (0,0,17,.02,.02,.51), (0,0,27,.04,-.01,.9),
]
WEAK = [(.6*rx,.6*ry,*p[2:]) for (rx,ry),p in zip(
    [(2,1),(-2,3),(3,-1),(-3,-2),(2,4),(4,-3)], FRONT)]
WIDE = [(rx,ry,*p[2:]) for (rx,ry),p in zip(
    [(23,-20),(-27,6),(6,32),(-16,-25),(32,18),(-34,-12)], FRONT)]
HOLD = [(9,0,0,.01,.005,.85), (-13,22,-5,.19,-.08,.62),
        (24,-19,17,-.16,.08,.67)]
SETS = {"front": FRONT, "weak": WEAK, "diverse": WIDE}
Z0 = np.column_stack((GRID, np.zeros(len(GRID))))


def rot(angles):
    x,y,z = map(radians,angles)
    a=np.array([[1,0,0],[0,cos(x),-sin(x)],[0,sin(x),cos(x)]])
    b=np.array([[cos(y),0,sin(y)],[0,1,0],[-sin(y),0,cos(y)]])
    c=np.array([[cos(z),-sin(z),0],[sin(z),cos(z),0],[0,0,1]])
    return c @ b @ a


def samples(setting, noise):
    camera = Z0 @ rot(setting[:3]).T + np.array(setting[3:])
    proj = camera @ TRUE_K.T
    pixels = proj[:,:2]/proj[:,2:]
    assert np.all((pixels >= 0) & (pixels < [W,H])) and (camera[:,2]>0).all()
    return camera, pixels, pixels+noise


def augment(p):
    return np.column_stack((p, np.ones(len(p))))


def normalize(points):
    center = points.mean(axis=0)
    radius = np.linalg.norm(points-center, axis=1).mean()
    if radius <= 0:
        raise ValueError("collapsed point set")
    s = np.sqrt(2)/radius
    m = np.array([[s,0,-s*center[0]],[0,s,-s*center[1]],[0,0,1]])
    return (augment(points) @ m.T)[:,:2], m


def fit_h(src, target):
    x,s = normalize(src)
    y,t = normalize(target)
    d = []
    for (u,v),(a,b) in zip(x,y):
        d.extend([[u,v,1,0,0,0,-a*u,-a*v,-a],
                  [0,0,0,u,v,1,-b*u,-b*v,-b]])
    _,sv,vt = np.linalg.svd(d,full_matrices=False)
    if sv[-2] < 1e-10*sv[0]:
        raise ValueError("homography support collapsed")
    h=np.linalg.solve(t, vt[-1].reshape(3,3) @ s)
    return h/np.linalg.norm(h[:, :2])


def products(a,b):
    return np.array([a[0]*b[0],a[0]*b[1]+a[1]*b[0],a[1]*b[1],
                     a[0]*b[2]+a[2]*b[0],a[1]*b[2]+a[2]*b[1],a[2]*b[2]])


def metrics(error):
    return {"count": int(len(error)), "median_px": float(np.median(error)),
            "p90_px":float(np.percentile(error,90)), "max_px":float(max(error))}


def run(poses,noise):
    train=[samples(p,n) for p,n in zip(poses,noise)]
    tblocks, local = [], []
    for _,_,uv in train:
        h=fit_h(GRID,uv)
        mapped=augment(GRID) @ h.T
        local.extend(np.linalg.norm(mapped[:,:2]/mapped[:,2:]-uv,axis=1))
        h=PIXEL_SCALE @ h
        a,b=h[:,0],h[:,1]
        orth=products(a,b)
        norm=products(a,a)-products(b,b)
        tblocks.extend(v/np.linalg.norm(v) for v in (orth,norm))
    _,sv,vt=np.linalg.svd(tblocks,full_matrices=False)
    # Operational warning line for this exact synthetic case, not a standard.
    ratio=sv[-2]/sv[0]
    result={"fit_homography":metrics(local),
            "singular_values":[float(x) for x in sv],
            "support_ratio":float(ratio),
            "noise_gap":float(sv[-2]/max(sv[-1],1e-16)),
            "supported_by_line":bool(ratio>=.03)}
    uv_all=np.concatenate([a[2] for a in train])
    counts,_,_=np.histogram2d(uv_all[:,0],uv_all[:,1],bins=[4,3],range=[[0,W],[0,H]])
    result["grid_counts"]=counts.astype(int).T.tolist()
    if ratio < 1e-12:
        result["model_status"]="degenerate"
        return result
    b=vt[-1]
    dual=np.array([[b[0],b[1],b[3]],[b[1],b[2],b[4]],[b[3],b[4],b[5]]])
    try:
        upper=np.linalg.cholesky(dual*np.sign(np.trace(dual))).T
    except np.linalg.LinAlgError:
        result["model_status"]="non_positive_definite"
        return result
    k=np.linalg.solve(PIXEL_SCALE, np.linalg.inv(upper))
    if k[2,2]<=0:
        result["model_status"]="degenerate"
        return result
    k/=k[2,2]
    result["model_status"]="supported" if ratio>=.03 else "fitted_but_under_supported"
    result["intrinsic"]=k.tolist()
    result["heldout"]={}
    for name,p in zip(("central","right_tilt","left_tilt"),HOLD):
        cam, truth, _=samples(p,np.zeros((len(GRID),2)))
        q=cam @ k.T
        delta=q[:,:2]/q[:,2:]-truth
        radius=np.linalg.norm((truth-[W/2,H/2])/[W/2,H/2],axis=1)
        error=np.linalg.norm(delta,axis=1)
        result["heldout"][name]={
            **metrics(error),
            "median_signed_uv_px": np.median(delta,axis=0).tolist(),
            "near_center": metrics(error[radius<.50]) if (radius<.50).any() else None,
            "outer": metrics(error[radius>=.50]) if (radius>=.50).any() else None,
        }
    return result


def verify():
    rng=np.random.default_rng(2081)
    noise=rng.normal(0,.16,(6,len(GRID),2))
    zero=np.zeros_like(noise)
    exact={name:run(p,zero) for name,p in SETS.items()}
    out={name:run(p,noise) for name,p in SETS.items()}
    assert exact["front"]["support_ratio"] < 1e-12
    assert all(max(abs(np.array(exact[n]["intrinsic"])-TRUE_K).ravel())<1e-8
               for n in ("weak","diverse"))
    assert out["front"]["fit_homography"]["p90_px"]<.5
    assert out["weak"]["fit_homography"]["p90_px"]<.5
    assert out["diverse"]["fit_homography"]["p90_px"]<.5
    assert out["diverse"]["support_ratio"] > 20*out["weak"]["support_ratio"]
    assert out["diverse"]["model_status"]=="supported"
    assert not out["weak"]["supported_by_line"] and not out["front"]["supported_by_line"]
    assert out["weak"]["heldout"]["left_tilt"]["p90_px"] > 10*out["diverse"]["heldout"]["left_tilt"]["p90_px"]
    assert out["diverse"]["heldout"]["right_tilt"]["p90_px"] < 9
    assert sum(map(sum,out["diverse"]["grid_counts"]))==378
    assert exact["front"]["model_status"] == "degenerate"
    assert out["diverse"]["heldout"]["central"]["outer"] is None
    # A noisy exact-degeneracy case can have a big adjacent singular-value gap.
    assert out["front"]["noise_gap"] > 100 and out["front"]["support_ratio"] < .001
    repeat = {name: {"available": 0, "unsupported": 0, "p90_px_left_tilt": []}
              for name in SETS}
    for seed in range(700,712):
        n=np.random.default_rng(seed).normal(0,.16,(6,len(GRID),2))
        for name,p in SETS.items():
            r=run(p,n)
            repeat[name]["unsupported"]+=int(not r["supported_by_line"])
            if "heldout" in r:
                repeat[name]["available"]+=1
                repeat[name]["p90_px_left_tilt"].append(r["heldout"]["left_tilt"]["p90_px"])
    assert repeat["diverse"]["available"] == 12
    assert repeat["diverse"]["unsupported"] == 0
    assert repeat["weak"]["unsupported"] == 12
    assert max(repeat["diverse"]["p90_px_left_tilt"]) < 7
    return {"noiseless":exact,"with_perturbation":out,"repeat_noise":repeat}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--json",action="store_true")
    args=p.parse_args()
    out=verify()
    if args.json:
        print(json.dumps(out,indent=2,allow_nan=False))
    else:
        print("PASS: degeneracy, weak coverage, held-out reprojection, and equal sample counts")
        for n,v in out["with_perturbation"].items():
            print(n,v["model_status"],
                  f"support={v['support_ratio']:.6f}; fit_p90_px={v['fit_homography']['p90_px']:.3f}",
                  "heldout_p90_px", [round(x["p90_px"],3) for x in v.get("heldout",{}).values()],
                  "grid",v["grid_counts"])
        for n,v in out["repeat_noise"].items():
            print("repeat",n,"available",v["available"],"unsupported",v["unsupported"],
                  "left-tilt p90 range", [round(f(v["p90_px_left_tilt"]),3) for f in (min,max)]
                  if v["available"] else [])
