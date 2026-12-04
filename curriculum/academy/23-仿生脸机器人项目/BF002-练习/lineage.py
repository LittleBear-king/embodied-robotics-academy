#!/usr/bin/env python3
"""Synthetic revision cards. Supports comparison, never approves motion."""
import json
from dataclasses import dataclass, replace

FIELDS=('mechanism','electronics','skin','calibration','software')

@dataclass(frozen=True)
class Card:
    run: str
    mechanism: str | None
    electronics: str | None
    skin: str | None
    calibration: str | None
    software: str | None

@dataclass(frozen=True)
class Calibration:
    name: str
    mechanism: str
    skin: str
    electronics: str

def validate(a, cals):
    if not a.run or not a.run.strip():
        return 'unknown_run'
    if len({c.name for c in cals})!=len(cals):
        return 'conflicting_calibration_catalog'
    if any(not getattr(a,k) for k in FIELDS):
        return 'unknown_component'
    c=next((c for c in cals if c.name==a.calibration),None)
    if c is None:
        return 'unknown_calibration_source'
    if (c.mechanism,c.skin,c.electronics)!=(a.mechanism,a.skin,a.electronics):
        return 'incompatible_calibration'
    return 'consistent_identity_only'

def compare(old,current,cals):
    a=validate(old,cals)
    b=validate(current,cals)
    changed=[k for k in FIELDS if getattr(old,k)!=getattr(current,k)]
    if old.run==current.run and changed:
        outcome='contradictory_run_card'
    elif not a.startswith('consistent') or not b.startswith('consistent'):
        outcome='needs_lineage_evidence'
    elif changed:
        outcome='matched_identity_not_established'
    else:
        outcome='identities_match_no_quality_claim'
    return {'historical':a,'current':b,'different_fields':changed,'comparison':outcome}

def fixture():
    baseline=Card('session-11','carrier-A','board-R2','skin-S1','zero-Z1','node-B1')
    changed=replace(baseline,run='session-17',mechanism='carrier-B')
    cals=[Calibration('zero-Z1','carrier-A','skin-S1','board-R2'),
          Calibration('zero-Z2','carrier-B','skin-S1','board-R2')]
    scenarios={'same_config_different_run':replace(baseline,run='session-12'),
       'mechanical_swap_stale_zero':changed,
       'mechanical_swap_new_zero':replace(changed,calibration='zero-Z2'),
       'unknown_skin':replace(baseline,skin=None,run='session-18'),
       'same_run_disagrees':replace(baseline,software='node-B2'),
       'untraceable_zero':replace(baseline,run='session-19',calibration='copy-of-zero')}
    return baseline,cals,scenarios

if __name__=='__main__':
    base,cals,s=fixture()
    print(json.dumps({k:compare(base,v,cals) for k,v in s.items()},sort_keys=True,indent=2))
