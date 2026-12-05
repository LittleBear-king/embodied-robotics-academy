"""Paper-only capstone. Optional replay reads only exact, pre-reviewed fixtures."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

REPLAY=(
("Y091-练习/window.py","0ea5636aeb0596433a2d652298e80ceabf006271e816309308ae70493b406ac2"),
("Y092-练习/ledger.py","ec1dc71d957e29e4cced20d3122973da6b24ace1d647344029e722b15be0dc05"),
("Y093-练习/pairs.py","73bd6717f2c08680ea1b35475bb09d596a2da024f0f761514a27a60d344567f5"),
("Y094-练习/baseline.py","e1fd2958b263c6e2e187b7d985a5b5e063d1d9cc4bfa464445e7325d512a2a6b"),
("Y095-练习/sessions.py","2ffecfcc471cc90ca8746bf23261069b36cf2a787c3a7177ba73aef126c973a6"),
("Y096-练习/replay.py","852de3f75e5509b9bd8d9b5b35dee8958dc05944e20e55c59f685b3e3fdba996"),
("Y097-练习/limits.py","005c5f43a7a44440ced8c4859d7ca1a5d5cb6d3bce266d850a22a428658b8dbe"),
("Y099-练习/audit.py","6bebe08b3aae8ef5b6de150441abece0d19844f542ebc3ee0c65dd0e00e3da24"))
STATIC=(
("Y098-练习/bundle.py","c3c4fd6868e126dfaacd44db0b423504f3c86d8ea016dacfdb11d45ae5ca50c0"),
("Y098-练习/纸面包/expected.json","a03432a6a9ff3dcf145b2b04ae66f170b46c492a68d97faad47f7e1ebfc9efe2"),
("Y098-练习/纸面包/input.json","93f852a8b7de0eb74db1da065969704b7040eb29763ccdc0d1096ccc260b4a8c"),
("Y098-练习/纸面包/manifest.sha256","ec7d2304f3552f4ff55c6b0ac829f64989d8a35e6c4c87e3b82d4f0a4fd5a910"))

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def gate(axes):
    if "F" in axes:
        return "refuted-paper-claim"
    return "supported-paper-claim" if all(x=="T" for x in axes) else "unresolved-paper-claim"

def worlds(axes):
    sets={"T":(True,),"F":(False,),"M":(False,True),"C":(False,True)}
    possible={all(w) for w in product(*(sets[a] for a in axes))}
    return {frozenset((True,)):"supported-paper-claim",
            frozenset((False,)):"refuted-paper-claim",
            frozenset((False,True)):"unresolved-paper-claim"}[frozenset(possible)]

def review():
    axes=("T","F","M")
    n=0
    for a in product("TFMC",repeat=3):
        must(gate(a)==worlds(a)==gate(a[::-1]),a)
        n+=1
    must(gate(axes)=="refuted-paper-claim","paper conjunction")
    print("paper_axes=replay_supported,all_timely_refuted,scope_missing")
    print(f"paper_conjunction={gate(axes)} independent_axis_tables={n}")
    print("real_model_device_permission_deployment=not_tested")

def replay(path):
    root=path.resolve(strict=True)
    files={}
    for rel,dig in REPLAY+STATIC:
        p=root/rel
        must(p.resolve(strict=True)==p and p.is_file(),rel)
        with p.open("rb") as f:
            raw=f.read(32769)
        must(len(raw)<=32768 and sha256(raw).hexdigest()==dig,f"digest: {rel}")
        files[rel]=raw
    # Verify fixed Y098 assets without executing the path-dependent Y098 script.
    _,exp,inp,manifest=(rel for rel,_ in STATIC)
    data=json.loads(files[inp])
    lhs,rhs=data["left"],data["right"]
    paired=[]
    for k in sorted(lhs):
        d=rhs[k]-lhs[k] if k in rhs else None
        paired.append([k,"missing" if d is None else "different" if d else "exact",d])
    must({"pairs":paired}==json.loads(files[exp]),"static Y098 paper data")
    for rel,_ in REPLAY:
        logs=[]
        for mode in ("-IB","-IOB"):
            p=subprocess.run((sys.executable,mode,"-"),input=files[rel],capture_output=True,timeout=10)
            must(p.returncode==0 and not p.stderr and p.stdout,rel)
            logs.append(p.stdout)
        must(logs[0]==logs[1],rel)
    print("fixed_replay=8_dual_mode Y098=4_static_files")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--route-dir",type=Path)
    args=parser.parse_args()
    if args.route_dir is not None:
        replay(args.route_dir)
    review()
