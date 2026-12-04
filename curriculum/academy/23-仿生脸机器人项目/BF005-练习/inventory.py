#!/usr/bin/env python3
"""Validate a synthetic actuator inventory. No network or control operation."""
from collections import Counter
from dataclasses import dataclass, replace
import json

@dataclass(frozen=True)
class Actuator:
    semantic: str
    model_token: str | None
    device_tag: str | None
    bus: str | None
    address: int | None
    current_epoch: str | None
    measured_epoch: str | None
    permit: str

def audit(rows, expected):
    semantics=Counter(x.semantic for x in rows)
    used_addr=Counter((x.bus,x.address) for x in rows
                      if x.bus is not None and x.address is not None)
    used_model=Counter(x.model_token for x in rows if x.model_token is not None)
    used_tag=Counter(x.device_tag for x in rows if x.device_tag is not None)
    reports={}
    for r in rows:
        if r.semantic not in expected:
            reports[r.semantic]='unexpected_semantic'
        elif semantics[r.semantic]!=1:
            reports[r.semantic]='ambiguous_semantic'
        elif r.model_token is None or r.device_tag is None or r.bus is None or r.address is None:
            reports[r.semantic]='incomplete_mapping'
        elif max(used_addr[(r.bus,r.address)],used_model[r.model_token],used_tag[r.device_tag])>1:
            reports[r.semantic]='identity_collision'
        elif not r.current_epoch or r.measured_epoch!=r.current_epoch:
            reports[r.semantic]='epoch_unverified'
        elif r.permit!='observer_only':
            reports[r.semantic]='permission_unverified'
        else:
            reports[r.semantic]='matched_for_observation_only'
    for name in expected-semantics.keys():
        reports[name]='missing_semantic'
    return reports

def samples():
    a=Actuator('lip_left','visual_lip_a','board-a:L','bus-a',3,'g2','g2','observer_only')
    b=Actuator('neck_yaw','virtual_yaw','neck-base','bus-b',3,'g2','g2','observer_only')
    c=Actuator('lip_right','visual_lip_b','board-b:R','bus-a',4,'g2','g2','observer_only')
    return {'lip_left','neck_yaw','lip_right'},{
        'separate_bus_same_id':[a,b,c],
        'address_collision':[a,replace(b,bus='bus-a'),c],
        'unknown_address':[a,b,replace(c,address=None)],
        'stale_epoch':[a,b,replace(c,measured_epoch='g1')],
        'unclear_permit':[a,b,replace(c,permit='unknown')],
        'label_reuse':[a,b,replace(c,device_tag=a.device_tag)],
        'missing':[a,b],
        'unexpected':[a,b,c,replace(c,semantic='experimental')]}
if __name__=='__main__':
    expected,cases=samples()
    print(json.dumps({k:audit(v,expected) for k,v in cases.items()},sort_keys=True,indent=2))
