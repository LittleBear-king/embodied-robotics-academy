"""Re-run the nine preceding fixed offline exercise versions, fail closed on changes."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

PINS=(
    ("RB051-练习/toe_off.py","4ec8190a60857bec2980301caabee06d504bcfb2685287867410cde905e95d3f"),
    ("RB052-练习/mirror_frames.py","3d098296aca02fd63f1873f45577a698937fb29bf1196a7c7ccad515671561f3"),
    ("RB053-练习/step_clearance.py","1a257f49d3dbcc83f44f6f2e5c1b9c05c37c912f8416fd6280f3c89196f3820e"),
    ("RB054-练习/energy_impulse.py","83e94f776e73a5567eca72bd1105d21b18c01ea8ec6463d3eed2d79ae42bd6ed"),
    ("RB055-练习/turn_contract.py","48f5e0476ef9ed957bc69a762cc0d43585cf837f8c58c956dc052e1b6760a8b9"),
    ("RB056-练习/step_response.py","c8a14284aa4b3cfa98216ab346f798dc7ab0ed34ef51480e80af075ba20ab3f1"),
    ("RB057-练习/terrain_profiles.py","680afab0838047d45a0279aedec7954b7e7b9a2b3e5a5262e3b9018575c3397a"),
    ("RB058-练习/friction_pairs.py","dca075b2a34bdfca1f362c9c2886314916e0f014959a78f2eff86aa8c37fb9b8"),
    ("RB059-练习/goal_and_fall.py","f8e01829de9eec3127016537caa841acd61a69ff98ca6d3f8157f50dad0d5137"),
)
BASE=Path(__file__).resolve().parents[1]

def execute(body,optimized,args=()):
    flag="-IOB" if optimized else "-IB"
    return subprocess.run([sys.executable,flag,"-",*args],input=body,
                          capture_output=True,check=True,timeout=15)

def stage():
    blobs=[]
    for p,expect in PINS:
        blob=(BASE/p).read_bytes()
        if sha256(blob).hexdigest()!=expect:
            raise ValueError("frozen offline fixture mismatch: "+p)
        blobs.append((p,blob))
    results={}
    for p,blob in blobs:
        for optimized in (False,True):
            execute(blob,optimized)
        plain=execute(blob,False,("report",)).stdout
        opt=execute(blob,True,("report",)).stdout
        if plain!=opt:
            raise ValueError("mode report mismatch: "+p)
        results[p.split("-",1)[0]]=dict(report_sha256=sha256(plain).hexdigest(),
                                      dual_mode_tests="passed")
    return dict(suite="paper-stage-only",fixtures=results,live_validation=False)

if __name__=="__main__":
    print(json.dumps(stage(),sort_keys=True))
