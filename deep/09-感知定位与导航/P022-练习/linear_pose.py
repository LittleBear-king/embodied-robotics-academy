"""Planar board-to-optical-frame pose initialization from synthetic point pairs."""
import argparse
import json
from math import radians, cos, sin
import numpy as np

K = np.array([[508., 0., 319.], [0., 512., 241.], [0., 0., 1.]])
P = np.array([(x*.032, y*.032) for y in range(-3,4) for x in range(-4,5)])
CHK = np.array([[-.118, -.080], [.091, -.072], [.106, .081], [-.120, .069], [.010,.010]])
T = np.array([.055, -.032, .68])


def rotation(roll, pitch, yaw):
    a,b,c = map(radians,(roll,pitch,yaw))
    rx=np.array([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])
    ry=np.array([[cos(b),0,sin(b)],[0,1,0],[-sin(b),0,cos(b)]])
    rz=np.array([[cos(c),-sin(c),0],[sin(c),cos(c),0],[0,0,1]])
    return rz @ ry @ rx


R = rotation(-12, 23, 8)


def xyz(xy):
    return np.column_stack((xy, np.zeros(len(xy))))


def form(R,t):
    M=np.eye(4)
    M[:3,:3]=R
    M[:3,3]=t
    return M


def project(K, M, board):
    c=xyz(board) @ M[:3,:3].T + M[:3,3]
    if not np.all(c[:,2] > 0):
        raise ValueError("nonpositive optical depth")
    y=c @ K.T
    return y[:,:2] / y[:,[2]]


def normalize(p):
    cent=p.mean(axis=0)
    scale=np.sqrt(2)/np.linalg.norm(p-cent,axis=1).mean()
    a=np.array([[scale,0,-scale*cent[0]], [0,scale,-scale*cent[1]], [0.,0.,1.]])
    return (p-cent)*scale, a


def principal_spreads(p):
    return np.linalg.svd(p-p.mean(axis=0),compute_uv=False) / np.sqrt(len(p))


def homography(src,dst):
    a,s=normalize(src)
    b,t=normalize(dst)
    d=[]
    for (x,y),(u,v) in zip(a,b):
        d.extend([[x,y,1,0,0,0,-u*x,-u*y,-u],
                  [0,0,0,x,y,1,-v*x,-v*y,-v]])
    _,sv,vt=np.linalg.svd(d,full_matrices=False)
    return np.linalg.solve(t,vt[-1].reshape(3,3) @ s), sv


def nearest_rotation(a):
    u,_,vt=np.linalg.svd(a)
    correction=np.eye(3)
    correction[2,2]=np.sign(np.linalg.det(u@vt))
    return u @ correction @ vt


def candidates(K,H,board):
    q=np.linalg.solve(K,H)
    scale=2/(np.linalg.norm(q[:,0])+np.linalg.norm(q[:,1]))
    for sign in (1.,-1.):
        r1,r2,t=(q*scale*sign).T
        approx=np.column_stack((r1,r2,np.cross(r1,r2)))
        r=nearest_rotation(approx)
        c=xyz(board) @ r.T + t
        yield form(r,t), float(c[:,2].min()), float(np.linalg.norm(r-approx))


def fit(k, board, image):
    if len(board)!=len(image) or len(board)<5:
        return {"status":"insufficient_pairs"}
    spread=principal_spreads(board)
    px=principal_spreads(image)
    report={"board_minor_major":float(spread[1]/max(spread[0],1e-15)),
            "image_minor_px":float(px[1]), "image_major_px":float(px[0])}
    if report["board_minor_major"]<1e-8:
        return {**report,"status":"board_geometry_degenerate"}
    if px[1]<6:
        return {**report,"status":"weak_image_support"}
    h,sv=homography(board,image)
    ratio=float(sv[-2]/sv[0])
    report.update(dlt_support=ratio, dlt_values=sv.tolist())
    if ratio<1e-6:
        return {**report,"status":"homography_degenerate"}
    c=list(candidates(k,h,board))
    report["candidate_min_z"]=[v[1] for v in c]
    viable=[(m,d) for m,z,d in c if z>0]
    if len(viable)!=1:
        return {**report,"status":"cheirality_unresolved"}
    m,d=viable[0]
    e=np.linalg.norm(project(k,m,board)-image,axis=1)
    return {**report,"status":"initializer", "T_optical_from_board":m.tolist(),
            "r_correction_F":d, "train_rms_px":float(np.sqrt(np.mean(e*e)))}


def independently_check(result, oracle):
    m=np.array(result["T_optical_from_board"])
    r=m[:3,:3]
    rel=r @ oracle[:3,:3].T
    angle=float(np.degrees(np.arccos(np.clip((np.trace(rel)-1)/2,-1,1))))
    truth=project(K,oracle,CHK)
    pred=project(K,m,CHK)
    return {
        "rotation_deg":angle,
        "translation_m":float(np.linalg.norm(m[:3,3]-oracle[:3,3])),
        "orthogonality_F":float(np.linalg.norm(r.T@r-np.eye(3))),
        "determinant":float(np.linalg.det(r)),
        "holdout_max_px":float(np.linalg.norm(pred-truth,axis=1).max()),
    }


def verify():
    oracle=form(R,T)
    uv=project(K,oracle,P)
    exact=fit(K,P,uv)
    scored=independently_check(exact,oracle)
    assert scored["rotation_deg"]<1e-5 and scored["translation_m"]<1e-10
    assert scored["orthogonality_F"]<1e-12 and abs(scored["determinant"]-1)<1e-12
    assert scored["holdout_max_px"]<1e-8
    near=fit(K,P,uv+np.random.default_rng(822).normal(0,.15,(len(P),2)))
    noise_score=independently_check(near,oracle)
    assert noise_score["translation_m"]<.005 and noise_score["holdout_max_px"]<1.
    line=P[P[:,1]==0]
    bad=fit(K,line,project(K,oracle,line))
    assert bad["status"]=="board_geometry_degenerate"
    grazing=fit(K,P,project(K,form(rotation(89.,0,0),T),P))
    assert grazing["status"]=="weak_image_support"
    distant=fit(K,P,project(K,form(R,T+[0,0,18]),P))
    assert distant["status"]=="weak_image_support"
    larger=fit(K,P*1000,uv)
    m_large=np.array(larger["T_optical_from_board"])
    assert np.linalg.norm(m_large[:3,3]-1000*T)<1e-7
    assert np.linalg.norm(m_large[:3,:3]-R)<1e-10
    assert np.linalg.norm(project(K,m_large,CHK*1000)-project(K,oracle,CHK))<1e-7
    for h_scale in (-23., .04):
        h,_=homography(P,uv)
        two=list(candidates(K,h_scale*h,P))
        assert sum(z>0 for _,z,_ in two)==1
        assert all(np.linalg.norm(m-oracle)<1e-9 for m,z,_ in two if z>0)
    inverse=np.linalg.inv(oracle)
    assert np.linalg.norm(inverse[:3,3]+T)>.1
    try:
        project(K,inverse,CHK)
    except ValueError:
        inverse_detected=True
    else:
        inverse_detected=False
    assert inverse_detected
    return {"exact":{**exact,"known_pose_check":scored},
            "small_noise":{**near,"known_pose_check":noise_score},
            "collinear":bad, "grazing":grazing, "distant":distant,
            "wrong_scale_diagnostic":{"board_model_scale":1000,
                                      "computed_translation_in_scaled_board_units":m_large[:3,3].tolist(),
                                      "pixel_fit_cannot_flag_this":True},
            "wrong_direction_rejected_in_oracle":inverse_detected}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--json",action="store_true")
    args=p.parse_args()
    result=verify()
    if args.json:
        print(json.dumps(result,indent=2,allow_nan=False))
    else:
        print("PASS: SE(3), holdout, two signs, scale, direction and degenerate views")
        for n in ("exact","small_noise","collinear","grazing","distant"):
            print(n,result[n]["status"],result[n].get("known_pose_check",
                                                     result[n]["image_minor_px"]))
