"""Civil planar/vertical homogeneous geometry on fictional frames only."""
import argparse
import json
from pathlib import Path

F,P,T="paper-flange","paper-plate","paper-tool"
POINTS={"center":(0,0,0),"axis":(2,0,0),"key":(1,1,1)}
HEAD=(F,P,1,(4,2,1))
OLD=dict(serial="paper-gripper-a",version="tool-v1",epoch=1)
NEW=dict(serial="paper-gripper-b",version="tool-v2",epoch=2)
OLD_CASE=dict(live=OLD,loaded=OLD,fp=HEAD,pt=(P,T,1,(1,3,2)),points=POINTS,
              witness={"center":(1,3,3),"axis":(-1,3,3),"key":(0,2,4)})
NEW_CASE=dict(live=NEW,loaded=NEW,fp=HEAD,pt=(P,T,3,(0,2,3)),points=POINTS,
              witness={"center":(2,2,4),"axis":(4,2,4),"key":(3,3,5)})


def rot(q,p):
    x,y,z=p
    a,b=((x,y),(-y,x),(-x,-y),(y,-x))[q]
    return (a,b,z)


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b))


def audit(z):
    for k in ("serial","version","epoch"):
        if z["live"][k]!=z["loaded"][k]:
            return dict(state="IDENTITY_REJECT",field=k)
    fs,fd,fq,ft=z["fp"]
    ps,pd,pq,pt=z["pt"]
    if (fs,fd,ps,pd)!=(F,P,P,T):
        return dict(state="CHAIN_FRAME_REJECT")
    if (type(fq) is not int or type(pq) is not int or not 0<=fq<=3 or not 0<=pq<=3):
        return dict(state="ROTATION_UNSUPPORTED")
    if tuple(z["points"])!=("center","axis","key") or set(z["witness"])!=set(POINTS):
        return dict(state="WITNESS_MISSING")
    q=(fq+pq)%4
    t=plus(ft,rot(fq,pt))
    result={}
    for name in POINTS:
        actual=plus(rot(q,z["points"][name]),t)
        expected=z["witness"][name]
        if actual!=expected:
            return dict(state="WITNESS_REJECT",point=name,
                        residual=[a-b for a,b in zip(actual,expected)])
        result[name]=list(actual)
    return dict(state="PAPER_GEOMETRY_PASS",rotation_quarters=q,
                flange_origin_of_tool=list(t),predict=result)


def report():
    return dict(contract="ARM007-paper-v1",hardware="NOT_RUN",cases={
      "prior_verified":audit(OLD_CASE),
      "new_verified":audit(NEW_CASE),
      "wrong_serial":audit(dict(NEW_CASE,loaded=dict(NEW,serial=OLD["serial"]))),
      "old_version":audit(dict(NEW_CASE,loaded=dict(NEW,version=OLD["version"]))),
      "old_epoch":audit(dict(NEW_CASE,loaded=dict(NEW,epoch=OLD["epoch"]))),
      "reversed_local_frame":audit(dict(NEW_CASE,pt=(T,P,3,(0,2,3)))),
      "unsupported_angle":audit(dict(NEW_CASE,pt=(P,T,4,(0,2,3)))),
      "missing_key":audit(dict(NEW_CASE,witness={"center":(2,2,4),"axis":(4,2,4)})),
      "stale_transform_claims_new":audit(dict(NEW_CASE,pt=OLD_CASE["pt"])),
      "same_center_wrong_heading":audit(dict(NEW_CASE,pt=(P,T,1,(0,2,3)))),
      "height_bit_wrong":audit(dict(NEW_CASE,witness=dict(NEW_CASE["witness"],key=(3,3,4)))),
    })


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")
