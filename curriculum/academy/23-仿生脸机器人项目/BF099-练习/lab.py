"""Offline by construction. Fixed packaged input, pure data, no hardware path."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
CONTRACT="v1"
KEYS={"bundle","mode","min_main_contract","file","digest","hardware_qualified"}
EXPECTED_ID_TARGET=[("smile","mouth"),("blink","lid")]
PEAK={"smile":4,"blink":3}


def reject(state):
    return dict(state=state,hardware_witness="NOT_RUN")

def offline(raw, manifest):
    if set(manifest)!=KEYS:
        return reject("MANIFEST_SHAPE_INVALID")
    if manifest["mode"]!="offline" or manifest["hardware_qualified"] is not False:
        return reject("MODE_REJECT")
    if manifest["file"]!="cues.json" or manifest["min_main_contract"]!=CONTRACT:
        return reject("MANIFEST_BOUNDARY_REJECT")
    if sha256(raw).hexdigest()!=manifest["digest"]:
        return reject("INPUT_BYTES_MISMATCH")
    try:
        data=json.loads(raw.decode("utf-8"))
    except (UnicodeError,ValueError):
        return reject("MALFORMED_INPUT")
    if (set(data)!={"bundle","period","units","actions"} or
        data["bundle"]!=manifest["bundle"] or data["bundle"]!="paper-face-v1" or
        data["period"]!="one-paper-slot" or data["units"]!="integer-proxy"):
        return reject("INPUT_CONTEXT_REJECT")
    actions=data["actions"]
    if not isinstance(actions,list) or any(not isinstance(x,dict) or
        set(x)!={"id","target","values"} for x in actions):
        return reject("ACTION_SHAPE_REJECT")
    if [(x["id"],x["target"]) for x in actions]!=EXPECTED_ID_TARGET:
        return reject("ACTION_ORDER_OR_TARGET_REJECT")
    result=[]
    tick=0
    for x in actions:
        values=x["values"]
        if (not isinstance(values,list) or len(values)!=(5 if x["id"]=="smile" else 3) or
            any(type(v) is not int or not 0<=v<=PEAK[x["id"]] for v in values) or
            values[0]!=0 or values[-1]!=0 or max(values)!=PEAK[x["id"]]):
            return reject("ACTION_EVIDENCE_REJECT")
        for v in values:
            result.append(dict(tick=tick, action=x["id"], mouth=v if x["target"]=="mouth" else 0,
                               lid=v if x["target"]=="lid" else 0))
            tick+=1
    return dict(state="PAPER_OFFLINE_PASS",trace=result,hardware_witness="NOT_RUN",
                source_sha256=manifest["digest"],profile=CONTRACT)


def report(raw,m):
    def shaped(transform):
        data=json.loads(raw)
        transform(data)
        x=json.dumps(data,sort_keys=True).encode("utf-8")
        return offline(x,dict(m,digest=sha256(x).hexdigest()))
    def target_bad(data):
        data["actions"][0]["target"]="lid"
    def nonneutral(data):
        data["actions"][0]["values"][-1]=1
    def wrong_tick(data):
        data["actions"][1]["values"].pop()
    def no_peak(data):
        data["actions"][1]["values"][1]=0
    def bool_sample(data):
        data["actions"][0]["values"][1]=True
    x=raw.replace(b"[0,2,4,2,0]",b"[0,2,3,2,0]",1)
    if x==raw or len(x)!=len(raw):
        raise ValueError("wrong tampering fixture")
    return dict(contract="BF099-paper-v1", cases={
        "canonical":offline(raw,m),
        "same_length_changed_bytes":offline(x,m),
        "wrong_mode":offline(raw,dict(m,mode="live")),
        "false_hardware_approval":offline(raw,dict(m,hardware_qualified=True)),
        "path_mismatch":offline(raw,dict(m,file="other.json")),
        "old_contract":offline(raw,dict(m,min_main_contract="v0")),
        "swapped_order_rehashed":shaped(lambda d:d["actions"].reverse()),
        "wrong_target_rehashed":shaped(target_bad),
        "nonneutral_rehashed":shaped(nonneutral),
        "short_action_rehashed":shaped(wrong_tick),
        "no_peak_rehashed":shaped(no_peak),
        "bool_sample_rehashed":shaped(bool_sample),
        "wrong_units_rehashed":shaped(lambda d:d.update(units="radians")),
    })


if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--new-dir",type=Path,required=True)
    dest=a.parse_args().new_dir
    raw=(HERE/"cues.json").read_bytes()
    manifest=json.loads((HERE/"manifest.json").read_text(encoding="utf-8"))
    r=report(raw,manifest)
    if r["cases"]["canonical"]["state"]!="PAPER_OFFLINE_PASS":
        raise SystemExit("received fixture blocked; no replay output")
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n",encoding="utf-8")
