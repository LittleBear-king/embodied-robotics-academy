#!/usr/bin/env python3
"""Paper routes only. Does not model geometry, loads, or devices."""
from dataclasses import dataclass
import json

@dataclass(frozen=True)
class Edge:
    a: str
    b: str
    role: str

def has_route(edges,source,target,role):
    if source==target:
        return True
    pending=[source]; seen={source}
    while pending:
        a=pending.pop()
        for e in edges:
            if e.role==role and e.a==a and e.b not in seen:
                if e.b==target: return True
                seen.add(e.b); pending.append(e.b)
    return False

def audit(edges):
    routes={
      'yaw_drive_reaches_carrier':has_route(edges,'yaw_motor','carrier','drive'),
      'left_drive_reaches_plate':has_route(edges,'left_motor','plate','drive'),
      'right_drive_reaches_plate':has_route(edges,'right_motor','plate','drive'),
      'plate_has_support_to_mount':has_route(edges,'plate','mount','reaction'),
      'camera_is_actuator':has_route(edges,'camera','plate','drive'),
      'plate_has_optic_readout':has_route(edges,'plate','camera','observation'),
    }
    required=['yaw_drive_reaches_carrier','left_drive_reaches_plate',
              'right_drive_reaches_plate','plate_has_support_to_mount']
    routes['paper_paths_complete']=all(routes[k] for k in required) and not routes['camera_is_actuator']
    return routes

def fixture():
    e=[Edge('yaw_motor','carrier','drive'),Edge('left_motor','left_rod','drive'),
       Edge('right_motor','right_rod','drive'),Edge('left_rod','plate','drive'),
       Edge('right_rod','plate','drive'),Edge('plate','carrier','reaction'),
       Edge('carrier','mount','reaction'),Edge('plate','camera','observation')]
    return {'reference':e,'missing_rod':[x for x in e if x.a!='left_rod'],
            'support_missing':[x for x in e if x.b!='mount'],
            'mislabelled_camera':[*e,Edge('camera','plate','drive')],
            'connector_is_not_a_drive':[x for x in e if x.a!='left_rod']+[Edge('left_rod','plate','reaction')]}
if __name__=='__main__':
    print(json.dumps({n:audit(e) for n,e in fixture().items()},indent=2,sort_keys=True))
