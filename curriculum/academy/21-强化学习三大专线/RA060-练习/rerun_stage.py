"""Reverify all fixed accepted sources before executing their verified bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

PINS={
    "RA051-练习/likelihood_ratio.py":"2805441b6fc05a915dc4d5dcfc3dc93f683c0521128e61d380747c2c1e127e63",
    "RA052-练习/reinforce.py":"b5832993d3413d9aa8b89e4fa9e0512c2d5585696b6223e45ed9fd20fbb655c0",
    "RA053-练习/advantage_baseline.py":"99d644ad81beba8e77fb9a3729e8199f047da888f53761f5140684236d3fc7f5",
    "RA054-练习/action_logprob.py":"f2387ef9bf4a968771c02ef220e7619d62f9f122e17003e9d67b3014d974685d",
    "RA055-练习/entropy_exploration.py":"d8b00b95b77dd31255188c9969d1d86323b124ec951b0dc3f59df68431049435",
    "RA056-练习/actor_critic.py":"67c9aa1ec6983c52dfc326ce1577b34eafc6c5401634aba2c4d387a05ebdacbb",
    "RA057-练习/gae_boundary.py":"554284e1b86a3ae69975a7d8c3d2cf2f3704bd39d630bd04ee7dd73e85e822ad",
    "RA058-练习/normalization.py":"f26d1594d34be90806e360a47184b02ede9f7c1bed882976a34abfded2647d0d",
    "RA059-练习/action_spaces.py":"f10389fb97c9f2096b4e4cd5e7e5c36e030d90b6bcf23e9306b0c48cdaf2d19e",
}


def verified(root):
    data={}
    for name,digest in PINS.items():
        raw=(root/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError("fixed offline digest mismatch: "+name)
        data[name]=raw
    return data


def run(raw,mode,*args):
    return subprocess.run([sys.executable,mode,"-",*args],input=raw,check=True,
                          capture_output=True,timeout=35).stdout


def replay(root):
    frozen=verified(root)
    results={}
    for name,raw in frozen.items():
        outs=[]
        for mode in ("-IB","-IOB"):
            run(raw,mode)
            outs.append(run(raw,mode,"report"))
        if not outs[0] or outs[0]!=outs[1]:
            raise ValueError("nonmatching offline reports: "+name)
        results[name]={"sha256":PINS[name],"report":json.loads(outs[0])}
    return {"offline_fixed":results,"status":"verified"}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--course-root",type=Path,default=Path(__file__).resolve().parent.parent)
    a=parser.parse_args()
    print(json.dumps(replay(a.course_root),ensure_ascii=False,sort_keys=True))
