"""Reverify fixed accepted classroom sources, then run the verified bytes only."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

PINS = {
    "RA041-练习/state_encoding.py": "7819324b2a13197a4fb84966c718ea6e229f07ffc187aaaaf17b01d2eafe37a4",
    "RA042-练习/target_network.py": "ce2ffa3cdd34bfc6d27444d9e4932fa9a519f8929276b090809cec4c3147fa81",
    "RA043-练习/replay_capacity.py": "06dfd77b7bf07f32b9eac3afef79b7e531b84cb00ca3bef3a52450af3002f69e",
    "RA044-练习/prioritized_replay.py": "9919ebe2959b025599a5b6314d4d9d276c8ef31dc4e3519492b755e554fce8cb",
    "RA045-练习/value_difference.py": "d0d756c1016e551ce11600fbdca0986f586952ac37aa9a411543178adf82a973",
    "RA046-练习/target_sync.py": "a917d5130b6a5ca3d81d0b11bb8940634cc1d582634e20d66d913a5222c51086",
    "RA047-练习/data_dependence.py": "3b6d5e68fad724ee75f21beca3cf92cec2fd564744bab299c010f91face83283",
    "RA048-练习/q_disagreement.py": "36b53d7b7cad189658aa86042ce7042b48d3b0e43bcbd97e2a2348ff5a42b4a5",
    "RA049-练习/weak_baseline.py": "db00b6a25dcf10c120b9d1b84b029d84a2ae8bbc4d067efefa4ad85bfd6efe85",
}


def verified(root):
    result = {}
    for name, digest in PINS.items():
        blob = (root / name).read_bytes()
        if hashlib.sha256(blob).hexdigest() != digest:
            raise ValueError("fixed offline digest mismatch: " + name)
        result[name] = blob
    return result


def run(blob, mode, *args):
    return subprocess.run([sys.executable, mode, "-", *args], input=blob,
                          check=True, capture_output=True, timeout=35).stdout


def replay(root):
    verified_blobs = verified(root)
    results = {}
    for name, blob in verified_blobs.items():
        by_mode = []
        for mode in ("-IB", "-IOB"):
            run(blob, mode)
            by_mode.append(run(blob, mode, "report"))
        if not by_mode[0] or by_mode[0] != by_mode[1]:
            raise ValueError("nonmatching offline reports: " + name)
        results[name] = {"sha256": PINS[name], "report": json.loads(by_mode[0])}
    return {"offline_fixed": results, "status": "verified"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--course-root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()
    print(json.dumps(replay(args.course_root), ensure_ascii=False, sort_keys=True))
