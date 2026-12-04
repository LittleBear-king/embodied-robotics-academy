"""BF260: replace symbolic profiles against an immutable mock contract. No driver."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

CONTRACT=b'BF260|mock-only|logical-channel:corner|units:symbolic-level|version:1\n'
CASES={
 'compact': {'id':'P1','onset':2,'hold':1,'release':2,'peak':3},
 'lingering': {'id':'P2','onset':2,'hold':4,'release':2,'peak':3},
 'foreign_driver_key': {'id':'P3','onset':2,'hold':1,'release':2,'peak':3,'driver':'forbidden'},
 'excess_peak': {'id':'P4','onset':2,'hold':1,'release':2,'peak':9},
 'missing_stage': {'id':'P5','onset':2,'release':2,'peak':3},
 'invalid_stage': {'id':'P6','onset':2,'hold':-1,'release':2,'peak':3},
}


def validate(profile):
    if set(profile)!={'id','onset','hold','release','peak'}:
        return 'schema'
    if not isinstance(profile['id'],str) or not profile['id']:
        return 'schema'
    if any(type(profile[k]) is not int for k in ('onset','hold','release','peak')):
        return 'schema'
    if profile['onset']!=2 or profile['release']!=2 or profile['hold'] not in range(5):
        return 'duration'
    return '' if 1<=profile['peak']<=4 else 'symbolic_limit'


def draft(profile):
    a,h,r,p=(profile[k] for k in ('onset','hold','release','peak'))
    # Offset is stored in half-symbolic-level units. Stages have two edges.
    return [(t,v) for t,v in enumerate([0,p,2*p]+[2*p]*h+[p,0])]


def run():
    frames,checks,review=[],[],[]
    active=None
    for case,profile in CASES.items():
        before=active
        digest=hashlib.sha256(CONTRACT).hexdigest()
        failure=validate(profile)
        if not failure:
            active=profile['id']
            frames.extend((case,*x) for x in draft(profile))
        after=hashlib.sha256(CONTRACT).hexdigest()
        checks.append((case,before,active,failure or 'valid_profile',digest,after))
        for axis in ('context_fit','naturalness','recognizability'):
            review.append((case,axis,'','not_collected' if not failure else 'not_applicable'))
    if [r[3] for r in checks]!=['valid_profile','valid_profile','schema','symbolic_limit','schema','duration']:
        raise RuntimeError('profile validation')
    if any(r[4]!=r[5] for r in checks) or [r[2] for r in checks]!=['P1']+['P2']*5:
        raise RuntimeError('atomic profile or mock contract')
    if [sum(row[0]==c for row in frames) for c in ('compact','lingering')]!=[6,9]:
        raise RuntimeError('duration contrast')
    return {
        'profiles.csv':('case,profile_json',[(n,json.dumps(p,sort_keys=True)) for n,p in CASES.items()]),
        'checks.csv':('case,active_before,active_after,reason,mock_contract_before,mock_contract_after',checks),
        'drafts.csv':('case,tick,half_level',frames),
        'review.csv':('case,axis,value,status',review),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        with (a.new_dir/'mock-contract.txt').open('xb') as f:f.write(CONTRACT)
        for name,(header,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF260: 2 symbolic replacements, 4 rejected proposals, mock contract unchanged')
