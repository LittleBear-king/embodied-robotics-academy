"""Offline evidence gate for fictional facial mechanisms."""
import json
from dataclasses import dataclass

@dataclass(frozen=True)
class Evidence:
    kind:str
    build:str
    route:str
    function:str
    source:str
    isolated:bool=True

REQUIRED={"structure","reference_pose","isolated_motion"}
FUNCTIONS={"pucker","corner_rotation"}

def assess(records,build,route):
    selected=[r for r in records if r.build==build and r.route==route]
    if not selected:
        return {"status":"no_evidence"}
    if any(r.kind not in REQUIRED or not r.source or r.function not in FUNCTIONS for r in selected):
        return {"status":"invalid_record"}
    used=[r for r in selected if r.kind!="isolated_motion" or r.isolated]
    values={r.function for r in used}
    if len(values)>1:
        return {"status":"conflicted"}
    missing=REQUIRED-{r.kind for r in used}
    if missing:
        return {"status":"insufficient","missing":sorted(missing)}
    # The motion observation may not be a reuse of the other source.
    k={r.source for r in used if r.kind!="isolated_motion"}
    if not any(r.source not in k and r.kind=="isolated_motion" for r in used):
        return {"status":"motion_not_independent"}
    return {"status":"fictional_match","function":values.pop()}

SAMPLE=(
    Evidence("structure","paper_A","inboard_pair","pucker","drawing-A"),
    Evidence("reference_pose","paper_A","inboard_pair","pucker","pose-A"),
    Evidence("isolated_motion","paper_A","inboard_pair","pucker","trace-A"),
    Evidence("structure","paper_A","outer_cam","corner_rotation","drawing-B"),
    Evidence("reference_pose","paper_A","outer_cam","corner_rotation","pose-B"),
    Evidence("isolated_motion","paper_A","outer_cam","corner_rotation","combined-B",False),
)
if __name__=="__main__":
    print(json.dumps({r:assess(SAMPLE,"paper_A",r) for r in ("inboard_pair","outer_cam","unknown")},
                     indent=2,sort_keys=True))
