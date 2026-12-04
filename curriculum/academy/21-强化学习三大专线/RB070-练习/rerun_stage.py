"""Re-run the nine preceding fixed offline exercise versions, fail closed on changes."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

PINS=(
    ('RB061-练习/sim_real_gap.py', 'c6073faa2cce63ce41889d7b4c2b3e3c132d0eb7a10ef688b1eda8068d5bab7a'),
    ('RB062-练习/no_load_conditions.py', '7cc8751ecfd2fe60d4998ab69dbaffa3619e6c893749c0cbe13447edfa21e699'),
    ('RB063-练习/load_thermal_context.py', 'a71a2f6100053f2b3da13a8182b95861786a79875ebbdf53daacc132085ef54d'),
    ('RB064-练习/covariate_support.py', '0887757ed5296904ffd184a0b5ee5039542989e44e10b80ccd3a2ebf1361772e'),
    ('RB065-练习/noise_audit.py', 'f38f8420076af09c6894d08305bb6a4aed8b2042bb7c5710f6c688fece9f41d6'),
    ('RB066-练习/delay_assembly.py', 'd749d7e8fe861785a4f8360fa444f4350cc7843aa1f5cf3e4a9fa3da3e67af46'),
    ('RB067-练习/posterior_reduction.py', '9aac30ae35ca399be7bd1603cd987d5277db38a61813ea659a0f2b265c9f8cd7'),
    ('RB068-练习/scaling_witness.py', 'fc76a741cae380107d466be6f48ccab96aa7828c1ef1c916b8350fd73cdd35cb'),
    ('RB069-练习/parameter_scope.py', 'd8af4cf4c1fa3792a88e56f9e830e5cd179895cc39496f271cf977bf74a1457a'),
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
