"""Hand acceptance table independent of gate implementation and golden file."""
import argparse
import json
from pathlib import Path

WITNESSES=(
 ("confirmed",()),
 ("boundary_zero_rate",()),
 ("new_asset",("revision_mismatch",)),
 ("new_support",("different_geometry",)),
 ("source_mismatch",("source_lineage_mismatch",)),
 ("out_of_scope_purpose",("purpose_not_authorized",)),
 ("mode_change",("different_abstraction",)),
 ("unpaired",("state_not_paired",)),
 ("training_not_validation",("wrong_evidence_role",)),
 ("missing_review",("incomplete_evidence",)),
 ("inside_unsampled",("inside_envelope_not_sampled",)),
 ("outside_envelope",("outside_envelope",)),
 ("unsupported_energy_claim",("claim_exceeds_validated_output",)),
 ("multiple_gates",("revision_mismatch","purpose_not_authorized","state_not_paired","outside_envelope")),
)

def real():
    rows=[]
    for case,reasons in WITNESSES:
        rows.append(dict(id=case,decision="not_supported" if reasons else "paper_replay_supported",
                   reasons=list(reasons),allowed_product=None if reasons else "signed_acceleration_residual_snapshot",
                   equipment_claim_allowed=False))
    # Enumerated finite support, not a rectangle or every combination of marginal values.
    coordinates=[["-3/5","0"],["-3/5","3/5"],["3/5","-3/5"],["3/5","0"]]
    return dict(schema="Z010-paper-assumption-handoff-v1",revision="paper-point-pendulum-r1",
          evidence_revision=["Z007-geometry","Z008-units","Z009-contrast"],envelope=["-3/5","3/5"],
          tested_states=coordinates,required_roles=["derivation","unit_contract","contrast_replay","independent_review"],
          cards=rows)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    path=p.parse_args().report
    want=(json.dumps(real(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    if path.read_bytes()!=want:
        raise ValueError("Z010 handoff oracle mismatch")
    print("Z010: fourteen cards agree with independent scope and evidence ledger")

if __name__=="__main__":
    main()
