"""A small, offline geometric example. Model lengths are not hardware settings."""
import json
from fractions import Fraction as F

def evaluate(takeup, initial_slack, path, terminated, max_travel):
    u,s,b=map(F,(takeup,initial_slack,max_travel))
    if s<0 or b<0:
        raise ValueError("negative slack or travel")
    if path!="documented_fixed_route" or terminated is not True:
        return {"state":"spool_only","travel":None,"slack":None}
    if u<=s:
        return {"state":"slack" if u<s else "just_taut","travel":F(0),"slack":s-u}
    d=u-s
    if d>b:
        return {"state":"infeasible_rigid_assumption","travel":None,"slack":None}
    return {"state":"geometric_pull","travel":d,"slack":F(0)}

def replay():
    mode="documented_fixed_route"
    return {k:evaluate(u,3,p,end,4) for k,u,p,end in (
        ("unlinked",5,"unknown",False),
        ("paying_out",-2,mode,True),
        ("taut_threshold",3,mode,True),
        ("geometric_pull",5,mode,True),
        ("infeasible",8,mode,True),
    )}

if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2,default=str))
