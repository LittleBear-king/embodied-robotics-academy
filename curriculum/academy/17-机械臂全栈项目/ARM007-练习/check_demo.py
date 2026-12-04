"""Manually computed witnesses and independent elementary homogeneous matrices."""
import json
from pathlib import Path
import sys

E={
 "prior_verified":{"state":"PAPER_GEOMETRY_PASS","rotation_quarters":2,
   "flange_origin_of_tool":[1,3,3],"predict":{"center":[1,3,3],"axis":[-1,3,3],"key":[0,2,4]}},
 "new_verified":{"state":"PAPER_GEOMETRY_PASS","rotation_quarters":0,
   "flange_origin_of_tool":[2,2,4],"predict":{"center":[2,2,4],"axis":[4,2,4],"key":[3,3,5]}},
 "wrong_serial":{"state":"IDENTITY_REJECT","field":"serial"},
 "old_version":{"state":"IDENTITY_REJECT","field":"version"},
 "old_epoch":{"state":"IDENTITY_REJECT","field":"epoch"},
 "reversed_local_frame":{"state":"CHAIN_FRAME_REJECT"},
 "unsupported_angle":{"state":"ROTATION_UNSUPPORTED"},
 "missing_key":{"state":"WITNESS_MISSING"},
 "stale_transform_claims_new":{"state":"WITNESS_REJECT","point":"center","residual":[-1,1,-1]},
 "same_center_wrong_heading":{"state":"WITNESS_REJECT","point":"axis","residual":[-4,0,0]},
 "height_bit_wrong":{"state":"WITNESS_REJECT","point":"key","residual":[0,0,1]},
}

def mul(m,p):
    return tuple(sum(a*b for a,b in zip(r,p)) for r in m)

def verify(path):
    data=json.loads(path.read_text(encoding="utf-8"))
    if data["contract"]!="ARM007-paper-v1" or data["hardware"]!="NOT_RUN" or data["cases"]!=E:
        raise ValueError("manual table")
    p=((0,-1,0,4),(1,0,0,2),(0,0,1,1),(0,0,0,1))
    olds=((0,-1,0,1),(1,0,0,3),(0,0,1,2),(0,0,0,1))
    news=((0,1,0,0),(-1,0,0,2),(0,0,1,3),(0,0,0,1))
    for variant,m in (("prior_verified",olds),("new_verified",news)):
        for name,x in (("center",(0,0,0,1)),("axis",(2,0,0,1)),("key",(1,1,1,1))):
            result=mul(p,mul(m,x))
            if result[-1]!=1 or list(result[:-1])!=E[variant]["predict"][name]:
                raise ValueError("independent homogeneous reference")
    print("ARM007 PASS: 11 synthetic cards; 6 independent point chains; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
