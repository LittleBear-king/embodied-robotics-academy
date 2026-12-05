"""Classroom-only acceptance matrix; no files, systems, or equipment are inspected."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

VERSION="paper-point-pendulum-r1"
SOURCE_IDS=("Z007-geometry", "Z008-units", "Z009-contrast")
REQUIRED=("derivation", "unit_contract", "contrast_replay", "independent_review")
A=Q(3,5)
SUPPORT={(A,-A),(-A,A),(A,Q(0)),(-A,Q(0))}
BASE=dict(version=VERSION,geometry="fixed_O_point_rod",source_ids=SOURCE_IDS,
          purpose="offline_paper_replay",role="validation",state=(A,-A),paired=True,
          evidence=REQUIRED,abstraction="ideal_bilateral",energy_claim=False)
CASES=(
 ("confirmed",{}),("boundary_zero_rate",{"state":(-A,Q(0))}),
 ("new_asset",{"version":"paper-point-pendulum-r2"}),
 ("new_support",{"geometry":"moving_pivot"}),
 ("source_mismatch",{"source_ids":("Z007-geometry","Z008-renamed","Z009-contrast")}),
 ("out_of_scope_purpose",{"purpose":"equipment_load_rating"}),
 ("mode_change",{"abstraction":"taut_string"}),
 ("unpaired",{"paired":False}),
 ("training_not_validation",{"role":"fit"}),
 ("missing_review",{"evidence":REQUIRED[:-1]}),
 ("inside_unsampled",{"state":(Q(0),Q(0))}),
 ("outside_envelope",{"state":(Q(4,5),Q(6,5))}),
 ("unsupported_energy_claim",{"energy_claim":True}),
 ("multiple_gates",{"version":"paper-point-pendulum-r2","paired":False,
                      "purpose":"equipment_load_rating","state":(Q(4,5),Q(6,5))}),
)

def decision(r):
    reasons=[]
    if r["version"]!=VERSION: reasons.append("revision_mismatch")
    if r["geometry"]!="fixed_O_point_rod": reasons.append("different_geometry")
    if r["source_ids"]!=SOURCE_IDS: reasons.append("source_lineage_mismatch")
    if r["purpose"]!="offline_paper_replay": reasons.append("purpose_not_authorized")
    if r["abstraction"]!="ideal_bilateral": reasons.append("different_abstraction")
    if not r["paired"]: reasons.append("state_not_paired")
    if r["role"]!="validation": reasons.append("wrong_evidence_role")
    if set(REQUIRED)-set(r["evidence"]): reasons.append("incomplete_evidence")
    s,w=r["state"]
    if max(abs(s),abs(w))>A: reasons.append("outside_envelope")
    elif (s,w) not in SUPPORT: reasons.append("inside_envelope_not_sampled")
    if r["energy_claim"]: reasons.append("claim_exceeds_validated_output")
    accepted=not reasons
    return accepted,reasons

def build():
    out=[]
    for n,edits in CASES:
        r=BASE|edits
        ok,reasons=decision(r)
        out.append(dict(id=n,decision="paper_replay_supported" if ok else "not_supported",
            reasons=reasons,allowed_product="signed_acceleration_residual_snapshot" if ok else None,
            equipment_claim_allowed=False))
    return dict(schema="Z010-paper-assumption-handoff-v1",revision=VERSION,
           evidence_revision=list(SOURCE_IDS),envelope=[str(-A),str(A)],
           tested_states=[[str(s),str(w)] for s,w in sorted(SUPPORT)],
           required_roles=list(REQUIRED),cards=out)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dst=p.parse_args().new_dir; dst.mkdir()
    (dst/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
