import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

PINS=(
    ("Y041-练习/units.py","8634b12e9398526de54ffc313c03b34e189cd03e563199c5a85fccc4791053aa",b"23625 finite ledgers"),
    ("Y042-练习/remix.py","8dbc7cd481da2ef07ce350d0f7a6fb7b22fc9dd827b0b369051d4c584b9a442f",b"131220"),
    ("Y043-练习/rare.py","bb89486d03d6a1107247dfec12db0ad853e27e5854fd1f7cc7420fee072fde1d",b"3280 7605"),
    ("Y046-练习/clips.py","5f2ed2e8f6348f275f6082b0dbee9c88863587c67172f6ce384932c21a161b93",b"6084 interval pairs 1099 graphs"),
    ("Y049-练习/recipe.py","d50b285c094660fd2f2691c8db3961f595973995eff2ada9e510495cd61b6103",b"integer-rank witnesses 11620"),
)

def main():
    p=argparse.ArgumentParser(description="Replay only the five exact approved synthetic lessons")
    p.add_argument("--route-dir",type=Path,default=Path(__file__).resolve().parents[1])
    path=p.parse_args().route_dir
    pending=[]
    for rel,digest,anchor in PINS:
        try:
            payload=(path/rel).read_bytes()
        except OSError:
            raise SystemExit(f"missing dependency: {rel}")
        if sha256(payload).hexdigest()!=digest:
            raise SystemExit(f"digest mismatch: {rel}")
        pending.append((rel,payload,anchor))
    reports=[]
    for rel,payload,anchor in pending:
        results=[]
        for mode in ("-IB","-IOB"):
            run=subprocess.run([sys.executable,mode,"-"],input=payload,capture_output=True,
                               check=False,timeout=15)
            if run.returncode or run.stderr:
                raise SystemExit(f"synthetic check failed: {rel} {mode}")
            results.append(run.stdout)
        if results[0]!=results[1] or anchor not in results[0]:
            raise SystemExit(f"unmatched output: {rel}")
        reports.append(f"{rel}: {sha256(results[0]).hexdigest()}")
    print(*reports,sep="\n")

if __name__=="__main__":
    main()
