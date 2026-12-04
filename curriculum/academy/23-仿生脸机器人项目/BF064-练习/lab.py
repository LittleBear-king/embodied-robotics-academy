"""Deterministic planar closed-loop ledger, not a simulation or real controller."""
from pathlib import Path
from fractions import Fraction as F
import copy,json,sys

ANGLES=[["1","0"],["4/5","3/5"],["3/5","4/5"],["0","1"],["4/5","-3/5"]]
def cases():
    b=dict(scope="plane-r1",joint_role="passive",hinge_axis=[0,0,1],
           lower_left=[0,0],lower_right=[4,0],bar=[4,0],
           left_arm=2,right_arm=2,
           rows=[dict(pose=i,left=a,right=a,right_pose=i) for i,a in enumerate(ANGLES)])
    out={"closed":b}
    for k in ("frozen","offset","within_bound","lag","wrong_epoch","missing_pose",
              "bad_axis","commanded_passive","bad_unit_vector","wrong_scope"):
        r=copy.deepcopy(b)
        if k=="frozen":
            for row in r["rows"]:row["right"]=ANGLES[0]
        if k=="offset":r["lower_right"]=[5,0]
        if k=="within_bound":r["lower_right"]=["17/4",0]
        if k=="lag":
            for row in r["rows"][1:]:row["right"]=ANGLES[row["pose"]-1]
        if k=="wrong_epoch":
            r["rows"][2]["right"]=ANGLES[1]
            r["rows"][2]["right_pose"]=1
        if k=="missing_pose":r["rows"][3]["right"]=None
        if k=="bad_axis":r["hinge_axis"]=[1,0,0]
        if k=="commanded_passive":r["joint_role"]="commanded"
        if k=="bad_unit_vector":r["rows"][4]["right"]=["1","1"]
        if k=="wrong_scope":r["scope"]="other"
        out[k]=r
    return out

def evaluate(r):
    s=[]
    for row in r["rows"]:
        why=None
        if (r["scope"],r["joint_role"],r["hinge_axis"])!=("plane-r1","passive",[0,0,1]):
            why="structure"
        elif row["right"] is None or row["right_pose"]!=row["pose"]:
            why="pairing"
        else:
            a,b=(tuple(map(F,row[k])) for k in ("left","right"))
            if any(sum(x*x for x in u)!=1 for u in (a,b)):why="unit-direction"
        if why:
            s.append(dict(status="unknown",reason=why,residual=None,norm_squared=None))
            continue
        left,bar,right=([F(x) for x in r[k]] for k in ("lower_left","bar","lower_right"))
        p=[x+y+r["left_arm"]*z for x,y,z in zip(left,bar,a)]
        q=[x+r["right_arm"]*y for x,y in zip(right,b)]
        d=[x-y for x,y in zip(p,q)];n=sum(x*x for x in d)
        s.append(dict(status="in-bound" if n<=F(1,16) else "out-of-bound",
                      reason=None,residual=list(map(str,d)),norm_squared=str(n)))
    return s

def main():
    r=cases();t=json.dumps(dict(raw=r,result={k:evaluate(v) for k,v in r.items()}),
                        sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(t,encoding="utf8")
    else:raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":main()
