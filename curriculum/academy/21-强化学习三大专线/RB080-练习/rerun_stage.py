"""Re-run the nine preceding fixed offline exercise versions, fail closed on changes."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

PINS=(
    ('RB071-练习/action_filter.py', '97bb016d4032d57a2d9f1690106cccd52946b8c5d8ac40a997cae92084b9b642'),
    ('RB072-练习/domain_randomization.py', '8dd6e6a4b365150fe0d5861c40bb377aebc81e602dfdabdb97e432215a294a67'),
    ('RB073-练习/joint_parameters.py', '2213519c21b2fc3add0bb723082efc9f43cdeea43a996ab377953ce594f07ea2'),
    ('RB074-练习/dynamics_randomization.py', '88c15b565b9498a5709148be1361759f21ff4f382432dcbf56f9e8e38764b78f'),
    ('RB075-练习/noise_injection.py', '12cfe58aa439dde577227c865204a8718c94c3b9a74531eef6f42ee10fad94e9'),
    ('RB076-练习/update_gate.py', '551e56892d7bebbecf26014724dc0ce0b6c100f91a1333cc4ac17de42f174d57'),
    ('RB077-练习/teacher_student.py', 'f77111a443b1d2bb7f250fb8c38526b50c870afb3ebaf8e82f108a9ac5f20d8a'),
    ('RB078-练习/adaptive_history.py', '9ab60111c244ed1d53fd2e6bf901d8d84d4a7ff9216da061c8dfc19745c8bac9'),
    ('RB079-练习/ablation_matrix.py', 'beebe5f7895612ab98b01bf80eac1878109fe2bf1fb9a643ff058826811e8fd0'),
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
