import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

PIN=(
("Y021","resample.py","13ecf67be8fae7236ff60ae7d8882045dbd36f945e4912ead13cc147d0d79899"),
("Y022","reorder.py","31cd9e34d988b9fb00a71a54ad4b0aae43928295822b877176a9371cdf73131d"),
("Y023","crop.py","b318faeaceb3f634cf72db08b5156ab2c01f2cb5d9692736d2af25b15f3965e4"),
("Y027","mask.py","cf4749449d8015341937d394018f8c2cebe2d1f0df14da59f44f248d4f25013b"),
("Y029","cues.py","0d80209ca772a7b71564dff447d8848794467909fa95a7419eb08436d51c1f59"),
)

def main():
    parser=argparse.ArgumentParser(description="Replay only the five pinned synthetic exercises.")
    parser.add_argument("--route-dir", type=Path, default=Path(__file__).resolve().parents[1],
                        help="directory containing Y021-练习/, ..., Y029-练习/; default: parent of this exercise folder")
    root=parser.parse_args().route_dir.resolve()
    frozen=[]
    for lesson, entry, expected in PIN:
        p=root/(lesson+"-练习")/entry
        if p.resolve()!=p or not p.is_file():
            raise SystemExit(f"Missing or redirected approved exercise: {lesson}")
        blob=p.read_bytes()
        if sha256(blob).hexdigest()!=expected:
            raise SystemExit(f"Hash mismatch; no exercise executed: {lesson}")
        frozen.append((lesson,blob))
    for lesson,blob in frozen:
        a,b=(subprocess.run((sys.executable,opt,"-"),input=blob,capture_output=True,
                            check=True,timeout=30).stdout for opt in ("-IB","-IOB"))
        if not a or a!=b:
            raise SystemExit(f"empty or inconsistent exercise: {lesson}")
        print(f"{lesson}: pinned bytes; normal and optimized output equal")

if __name__=="__main__":
    main()
