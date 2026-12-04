#!/usr/bin/env python3
"""Read-side state inspection. All timestamps and records are synthetic."""
from dataclasses import dataclass, replace
import json

@dataclass(frozen=True)
class Sample:
    boot: str
    domain: str
    capture: int
    receipt: int
    generation: int
    value: int
    kind: str

@dataclass(frozen=True)
class State:
    boot: str
    domain: str
    now: int
    generation: int
    target: int
    encoder: Sample | None
    optical: Sample | None

def assess(state, age_limit=35):
    if age_limit<0 or state.now<0: raise ValueError('negative time')
    def label(reading, sensor):
        if reading is None: return 'missing'
        if reading.kind!=sensor or reading.domain!=state.domain: return 'untrusted_basis'
        if reading.boot!=state.boot or reading.generation!=state.generation: return 'wrong_run'
        if not 0<=reading.capture<=reading.receipt<=state.now: return 'impossible_order'
        if state.now-reading.capture>age_limit: return 'stale'
        return 'fresh_agrees' if reading.value==state.target else 'fresh_disagrees'
    a=label(state.encoder,'axis')
    b=label(state.optical,'surface')
    return {'target_only':state.target,'axis':a,'surface':b,
            'current_observation_agrees':a==b=='fresh_agrees'}

def cases():
    a=Sample('boot-b','host-b',52,56,4,2,'axis')
    b=Sample('boot-b','host-b',51,65,4,2,'surface')
    good=State('boot-b','host-b',75,4,2,a,b)
    return {'good':good,'refresh_without_new_sample':replace(good,now=93),
            'cache_resent':replace(good,now=93,optical=replace(b,receipt=92)),
            'future_sample':replace(good,optical=replace(b,capture=67)),
            'other_clock':replace(good,optical=replace(b,domain='device-unknown')),
            'no_surface':replace(good,optical=None),
            'fresh_miss':replace(good,optical=replace(b,value=1)),
            'unchanged_number_wrong_run':replace(good,encoder=replace(a,boot='boot-a')),
            'slot_recreated':replace(good,encoder=replace(a,generation=3))}
if __name__=='__main__':
    print(json.dumps({k:assess(s) for k,s in cases().items()},sort_keys=True,indent=2))
