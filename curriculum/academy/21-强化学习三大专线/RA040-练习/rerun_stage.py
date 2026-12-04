"""Replay only the nine previously accepted, immutable offline RA lessons."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

PINS = (
    ("RA031-练习/epsilon_greedy.py","716e82a04bf689244ff5ea3c3335603384000413dd804c964639123d16be0593"),
    ("RA032-练习/importance_weights.py","3c05023a1a9c2bc6a32a62885abddafc5eb672c9b0ec24b4ccb9fb693c92721b"),
    ("RA033-练习/sarsa_trace.py","063ac957743d244c0e749406df4bf2c9680476d8e36a8ca0bb4d684b4241d860"),
    ("RA034-练习/q_backup.py","a21a88cc0456a630a56cad8c88972e8f5e500094ddf1cb188a58fffe0540f232"),
    ("RA035-练习/double_q_bias.py","6d555aba3ed07b7d186910c5445ea30e8b1335fdd1c7e69a4fed813682ac3e2c"),
    ("RA036-练习/return_distribution.py","3e04bf12758b156fd6340df3b9c6a9c45486edab1c1cc4af881772a036fa6194"),
    ("RA037-练习/annealing_clock.py","1af99359764f6a437622aa0018f493253c32fa302c204a4ffa3c7b26e7496b5d"),
    ("RA038-练习/sparse_reward.py","eb69c8c5a426616823740e90872d44e58988090926869463958d30bc27f2bb1d"),
    ("RA039-练习/seed_streams.py","4b0989e07f204744fb79ce6d1ca4f92cfebfc8a2af23c9407490c7756bf2cf96"),
)
DEFAULT = Path(__file__).resolve().parents[1]


def invoke(blob,mode,args=()):
    return subprocess.run([sys.executable,mode,"-",*args],input=blob,
                          capture_output=True,check=True,timeout=35).stdout


def stage(root):
    prepared = []
    for rel,digest in PINS:
        blob = (root/rel).read_bytes()
        if sha256(blob).hexdigest() != digest:
            raise ValueError("fixed offline digest mismatch: "+rel)
        prepared.append((rel,digest,blob))
    records = {}
    for rel,digest,blob in prepared:
        for mode in ("-IB","-IOB"):
            invoke(blob,mode)
        a = invoke(blob,"-IB",("report",))
        b = invoke(blob,"-IOB",("report",))
        if not a or a != b or not isinstance(json.loads(a),dict):
            raise ValueError("mode report invalid: "+rel)
        records[rel.split("-",1)[0]] = {
            "input_sha256":digest, "report_sha256":sha256(a).hexdigest(),
            "both_modes_passed":True}
    return {"suite":"RA031-039-frozen-v1","fixtures":records,
            "physical_authorized":False,"hardware_validated":False}


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("at most one fixed course-root argument")
    print(json.dumps(stage(Path(sys.argv[1]) if len(sys.argv) == 2 else DEFAULT),sort_keys=True))
