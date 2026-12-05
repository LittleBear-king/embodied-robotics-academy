"""Independent paper check using signed orthogonal arms and explicit witnesses."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

def expect(flag,label):
    if not flag: raise ValueError(label)
def active(name,z,proj,res,target="comparable"):
    return dict(id=name,status=target,values=dict(moment=["0","0",str(z)],projected=str(proj),
                                                estimate_minus_reference=None if res is None else str(res)))
def reject(name,status):
    return dict(id=name,status=status,values=None)
def expected():
    e=Q(-23,4)
    # Separate vertical and horizontal lever arms, then add the independent couple.
    v=-20*Q(3,10)
    shifted=-20*Q(2,10)
    tilted=2*(-4)-3*3
    projected=Q(4,5)*tilted
    expect((v,shifted,tilted,projected)==(-6,-4,-17,Q(-68,5)),"hand moments")
    # F is negative and the arm positive, so both endpoints follow monotonicity.
    lo=-21*Q(31,100); hi=-19*Q(29,100)
    bound=(e-hi,e-lo)
    expect(lo==Q(-651,100) and hi==Q(-551,100) and bound==(Q(-6,25),Q(19,25)),"hand box")
    return dict(schema="Z016-paper-independent-load-v1",units="m N N m",
       results=[
        active("direct_reference",-6,-6,Q(1,4)),
        active("with_free_couple",-5,-5,Q(-3,4)),
        active("move_report_point",-4,-4,None,target="reference_only_other_axis_line"),
        active("tilted_axis",-17,Q(-68,5),Q(1,10)),
        reject("reaction_reversed","actor_not_aligned"),
        reject("different_frame","frame_not_aligned"),
        reject("reference_from_estimate","common_evidence_path"),
        reject("wrong_snapshot","time_unpaired"),
        reject("missing_reference","reference_missing"),
        reject("axis_not_normalized","axis_not_unit")],
       uncertainty=dict(reference=[str(lo),str(hi)],residual=list(map(str,bound)),
                        estimate_consistent=True,all_within_half=False))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    want=(json.dumps(expected(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    expect(p.parse_args().report.read_bytes()==want,"independent reference oracle mismatch")
    print("Z016: signed lever-arm, projection, and reference-independence cards match")
if __name__=="__main__":
    main()

