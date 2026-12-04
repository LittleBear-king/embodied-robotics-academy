"""Independent acceptance table for the complete frozen didactic paper ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys

D={
    "same_length_changed_bytes":"INPUT_BYTES_MISMATCH","wrong_mode":"MODE_REJECT",
    "false_hardware_approval":"MODE_REJECT","path_mismatch":"MANIFEST_BOUNDARY_REJECT",
    "old_contract":"MANIFEST_BOUNDARY_REJECT","swapped_order_rehashed":"ACTION_ORDER_OR_TARGET_REJECT",
    "wrong_target_rehashed":"ACTION_ORDER_OR_TARGET_REJECT","nonneutral_rehashed":"ACTION_EVIDENCE_REJECT",
    "short_action_rehashed":"ACTION_EVIDENCE_REJECT","no_peak_rehashed":"ACTION_EVIDENCE_REJECT",
    "bool_sample_rehashed":"ACTION_EVIDENCE_REJECT","wrong_units_rehashed":"INPUT_CONTEXT_REJECT",
}
POSITIONS=((0,0),(2,0),(4,0),(2,0),(0,0),(0,0),(0,3),(0,0))

def verify(report_path):
    root=Path(__file__).resolve().parent
    r=json.loads(report_path.read_text(encoding="utf-8"))
    if r["contract"]!="BF099-paper-v1" or set(r["cases"])!=set(D)|{"canonical"}:
        raise ValueError("bundle or card inventory")
    for key,state in D.items():
        if r["cases"][key]!=dict(state=state,hardware_witness="NOT_RUN"):
            raise ValueError("negative outcome: "+key)
    c=r["cases"]["canonical"]
    digest=sha256((root/"cues.json").read_bytes()).hexdigest()
    if c["state"]!="PAPER_OFFLINE_PASS" or c["hardware_witness"]!="NOT_RUN" or c["source_sha256"]!=digest or c["profile"]!="v1":
        raise ValueError("scope or identity")
    rows=c["trace"]
    if len(rows)!=8:
        raise ValueError("trace length")
    for i,(mouth,lid) in enumerate(POSITIONS):
        expected=dict(tick=i,action="smile" if i<5 else "blink",mouth=mouth,lid=lid)
        if rows[i]!=expected:
            raise ValueError("trace replay: "+str(i))
    print("BF099 PASS: 13 paper cards, 8 replay slots, hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
