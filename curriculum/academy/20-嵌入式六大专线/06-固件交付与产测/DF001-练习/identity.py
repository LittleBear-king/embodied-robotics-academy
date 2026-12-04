#!/usr/bin/env python3
"""Synthetic build and station records, only in memory."""
from hashlib import sha256
from dataclasses import dataclass, replace
import json

def digest(b):
    return sha256(b).hexdigest()
@dataclass(frozen=True)
class Build:
    source: str
    profile: str
    artifact: str
    hardware: str
@dataclass(frozen=True)
class Station:
    run: str
    hardware_readout: str | None
    active_slot: str | None
    image_readout: str | None
    staging_image: str | None
    programm_ok: bool

def assess(build, expected, station):
    if not station.run or not station.hardware_readout or not station.active_slot:
        return 'unknown_station_identity'
    if station.hardware_readout != build.hardware:
        return 'hardware_mismatch'
    if expected != build.artifact:
        return 'published_artifact_mismatch'
    if not station.image_readout:
        return 'active_image_unknown'
    if station.image_readout != build.artifact:
        return 'active_image_mismatch'
    return 'identity_match_function_untested'

def fixture():
    dev=digest(b'owned synthetic dev output')
    rel=digest(b'owned synthetic release output')
    b=Build('src-11','release',rel,'H1')
    d=Build('src-11','debug',dev,'H1')
    ok=Station('s1','H1','A',rel,rel,True)
    data={'checked_same':(b,rel,ok),
          'same_source_wrong_profile':(b,dev,replace(ok,image_readout=d.artifact)),
          'write_said_ok_old_active':(b,rel,replace(ok,active_slot='B',image_readout=dev)),
          'staging_known_active_unknown':(b,rel,replace(ok,image_readout=None)),
          'wrong_board':(b,rel,replace(ok,hardware_readout='H2')),
          'boot_missing_card':(b,rel,replace(ok,active_slot=None))}
    return data

if __name__=='__main__':
    print(json.dumps({k:assess(*v) for k,v in sorted(fixture().items())},indent=2))
