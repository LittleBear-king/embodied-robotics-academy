import argparse
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    p.add_argument("--workshop",type=Path,required=True)
    a=p.parse_args()
    base=json.loads(a.report.read_text())
    variants=[]
    v=copy.deepcopy(base);v["identity"]="not-the-frozen-workshop";variants.append(v)
    v=copy.deepcopy(base);v["rows"]["B02"]=["CHOSEN",[["R","0","4"]],"576/25"];variants.append(v)
    v=copy.deepcopy(base);v["rows"]["B03"][1].pop();variants.append(v)
    v=copy.deepcopy(base);v["rows"]["B08"]=["OUTSIDE",[],None];variants.append(v)
    with tempfile.TemporaryDirectory() as d:
        for i,item in enumerate(variants):
            target=Path(d)/f"bad{i}.json"
            target.write_text(json.dumps(item))
            mode="-IOB" if sys.flags.optimize else "-IB"
            check=subprocess.run([sys.executable,mode,str(Path(__file__).with_name("check_demo.py")),
                                  str(target),"--workshop",str(a.workshop)],capture_output=True,text=True)
            if check.returncode!=1 or not any(word in check.stderr for word in
                ("identity mismatch","wrong branch","fixed card mismatch")):
                raise SystemExit(f"negative case {i} not rejected by required check")
    print("ARM030: four expected rejections")


if __name__=="__main__":
    main()
