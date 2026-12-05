"""Independent paper checks: explicit null witnesses and elimination contrasts."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

def require(b,reason):
    if not b: raise ValueError(reason)
def format_target(n,w,f):
    return dict(id=n,estimable_on_A=f,identifiable_prediction=str(w[0]) if f else None,
                witnesses=list(map(str,w)))
def oracle():
    e=Q(1,1000)
    # Subtract first observation from second. Only the second coefficient remains.
    v0=((3+e)-3)/e; v1=((3+2*e)-3)/e
    require((3-v0,v0,3-v1,v1)==(2,1,1,2),"near-collinear hand inverse")
    # The primary and alternate candidates satisfy beta1+beta2=3; differ in two unseen directions.
    primary=(2,1,4); alternative=(1,2,7)
    require(primary[0]+primary[1]==alternative[0]+alternative[1]==3,"unseen contrast")
    require((primary[0]-primary[1],alternative[0]-alternative[1])==(1,-1),"held difference")
    return dict(schema="Z017-paper-identifiability-v1",
        designs=[
            dict(id="A",rank=1,outputs=["3","6","-3"],alternate=["3","6","-3"]),
            dict(id="repeated_A",rank=1,count=24),
            dict(id="A_plus_first_hold",rank=2,outputs=["3","6","-3","1"]),
            dict(id="qualified_union",rank=3,outputs=["3","6","-3","1","4"]),
            dict(id="unpaired_hold_excluded",rank=1,eligible_count=3)],
        targets=[
            format_target("identified_sum",(3,3),True),
            format_target("multiple_of_sum",(9,9),True),
            format_target("first_parameter",(2,1),False),
            format_target("signed_difference",(1,-1),False),
            format_target("third_parameter",(4,7),False)],
        near_collinear=dict(det="1/1000",observed=["3","3001/1000"],observation_delta=["0","1/1000"],
                            fitted=["2","1"],after=["1","2"]))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    want=(json.dumps(oracle(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    require(p.parse_args().report.read_bytes()==want,"paper null-space oracle mismatch")
    print("Z017: row-space predictions, null witnesses, and sensitivity match")
if __name__=="__main__":
    main()

