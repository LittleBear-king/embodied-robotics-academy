"""Verify a fixed classroom bundle; never execute instructions read from it."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROLES={"paper_replay.py":"source","raw_trials.json":"raw","paper_spec.json":"config",
       "expected_report.json":"expected"}
FIELDS={"package","source_id","source_kind","runtime","command","limit","assets"}
BASE={"package":"paper-handoff-1","source_id":"paper-source-1",
      "source_kind":"synthetic-manual","runtime":"Python 3.10+ standard library",
      "command":"python3 -B audit_handoff.py MANIFEST_SHA",
      "limit":"paper-only; no device, network or external data"}

def digest(blob):
    return sha256(blob).hexdigest()

def unique(items):
    result={}
    for key,value in items:
        if key in result: raise ValueError("duplicate JSON key")
        result[key]=value
    return result

def read_json(wire):
    def bad_constant(token):
        raise ValueError("unsupported JSON constant")
    return json.loads(wire.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad_constant)

def check_integrity(manifest, files, expected_sha):
    if digest(manifest)!=expected_sha:
        return "manifest-mismatch"
    spec=read_json(manifest)
    if type(spec) is not dict or set(spec)!=FIELDS or any(spec[k]!=v for k,v in BASE.items()):
        return "metadata-invalid"
    if type(spec["assets"]) is not dict or set(spec["assets"])!=set(ROLES) or set(files)!=set(ROLES):
        return "asset-set-mismatch"
    for name,role in sorted(ROLES.items()):
        item=spec["assets"][name]
        if type(item) is not dict or set(item)!={"role","sha256"} or item["role"]!=role:
            return "asset-role-mismatch"
        if item["sha256"]!=digest(files[name]):
            return "asset-hash-mismatch"
    return "integrity-ok"

def command_line(expected_sha):
    root=Path(__file__).resolve().parent
    wire=(root/"manifest.json").read_bytes()
    files={name:(root/name).read_bytes() for name in ROLES}
    state=check_integrity(wire,files,expected_sha)
    if state!="integrity-ok":
        print(state)
        return 1
    # Fixed exercise module, not a path, command, or program from the manifest.
    from paper_replay import replay
    replayed=replay(read_json(files["raw_trials.json"]),read_json(files["paper_spec.json"]))
    if replayed!=files["expected_report.json"]:
        print("output-mismatch")
        return 1
    print("integrity-ok")
    print(replayed.decode("ascii"),end="")
    return 0

if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("supply classroom manifest SHA from the frozen lecture")
    raise SystemExit(command_line(sys.argv[1]))
