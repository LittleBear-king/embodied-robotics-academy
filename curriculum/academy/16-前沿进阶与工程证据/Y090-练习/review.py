"""Paper-only evidence exercise. Optional replay: exact six vetted Python bytes."""
import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path
import subprocess
import sys

FROZEN=(
("Y081-练习/interface.py","8abd33bc61fa3763282c84e53d1ec7c8f5d7e5cd2d3a2ebc4a4f3f00b94c3b7a"),
("Y083-练习/composition.py","15b4697ffa0d7517cf2451f75a4ac7aa1fbc7b738e60e22a26a85705dbd18492"),
("Y084-练习/gaps.py","4e8b85e727cae9a9bade9b89327589789bee68a7794e303286fdfdc812aaaeae"),
("Y085-练习/roles.py","c19e09a3dd5e05058795238e8163398d08942c7730a09661bb6a7363c84fa526"),
("Y088-练习/labels.py","2a942f352ec55e307763052f48ff7d0184dec193311623ea32b55fbcf3d40c68"),
("Y089-练习/tickets.py","d39623c3871c1bceb9f0f91d5152b8bbf5a31d3d1fffc0011bf300dad75dea97"))

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def vector(rows):
    values=[0,0,0]
    for axis,scope,mark in rows:
        if scope:
            values[axis]|=mark
    return tuple(("missing","supported","contradicted","conflict")[v] for v in values)

def reference(rows):
    lookup={frozenset():"missing",frozenset({1}):"supported",
            frozenset({2}):"contradicted",frozenset({1,2}):"conflict"}
    return tuple(lookup[frozenset(mark for axis,scope,mark in rows
                                  if axis==i and scope and mark)] for i in range(3))

def review():
    r=((0,True,1),(1,False,1),(2,True,1),(2,True,2),(1,True,0))
    must(vector(r)==("supported","missing","conflict"),r)
    alphabet=tuple(product(range(3),(False,True),(0,1,2)))
    n=0
    for rows in product(alphabet,repeat=4):
        expected=reference(rows)
        must(vector(rows)==expected==vector(tuple(reversed(rows))),rows)
        n+=1
    print("paper_vector=supported,missing,conflict")
    print(f"independent_evidence_tables={n}")

def replay(path):
    root=path.resolve(strict=True)
    verified=[]
    # Validate the entire allowlist before executing anything.
    for rel,digest in FROZEN:
        p=root / rel
        must(p.resolve(strict=True)==p and p.is_file(),f"not a regular listed path: {rel}")
        with p.open("rb") as f:
            data=f.read(32769)
        must(len(data)<=32768 and sha256(data).hexdigest()==digest,f"digest: {rel}")
        verified.append((rel,data))
    for rel,data in verified:
        out=[]
        for mode in ("-IB","-IOB"):
            p=subprocess.run((sys.executable,mode,"-"),input=data,capture_output=True,timeout=10)
            must(p.returncode==0 and not p.stderr and p.stdout, rel)
            out.append(p.stdout)
        must(out[0]==out[1],f"mode mismatch: {rel}")
    print("six_pinned_offline_exercises=both_modes_match")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--route-dir",type=Path)
    args=p.parse_args()
    if args.route_dir is not None:
        replay(args.route_dir)
    review()
