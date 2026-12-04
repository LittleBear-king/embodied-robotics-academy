from argparse import ArgumentParser
from copy import deepcopy
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

KEYS={'P1':'P','P2':'P','H1':'H','H2':'H','H3':'H','H4':'H'}
PIN={'id':'X030-paper-v1','primary':'new-minus-old-first-success',
     'guard':'new-actual-timeout','gain_strictly_above':'1/5','guard_at_most':'1/8',
     'stratum_weights':{'P':'1/2','H':'1/2'}}

def audit(f):
    c=f['contract']
    if any(c.get(k)!=v for k,v in PIN.items()):
        return {'status':'contract_mismatch'}
    if c['freeze_event']>=c['first_visibility']:
        return {'status':'not_preobserved'}
    if c['previously_explored']:
        return {'status':'confirmation_reused'}
    rows=f['rows']
    if len(rows)!=len(KEYS) or {row[0]:row[1] for row in rows}!=KEYS:
        return {'status':'identity_inventory'}
    if sorted(f['joint_missing_H4'])!=[[0,1],[1,0]]:
        return {'status':'completion_contract'}
    for i,s,o,n,t in rows:
        if o not in (0,1) or ((n is None or t is None) if i!='H4' else (n,t)!=(None,None)):
            return {'status':'observation_contract'}
        if i!='H4' and (n not in (0,1) or t not in (0,1) or n+t>1):
            return {'status':'observation_contract'}
    world=[]
    for z,w in sorted(f['joint_missing_H4']):
        gain=Q()
        guard=Q()
        for i,s,o,n,t in rows:
            weight=Q(c['stratum_weights'][s])/list(KEYS.values()).count(s)
            if i=='H4':
                n,t=z,w
            gain+=weight*(n-o)
            guard+=weight*t
        world.append({'completion':z,'gain':str(gain),'guard':str(guard),
                      'joint_gate': gain>Q(c['gain_strictly_above']) and guard<=Q(c['guard_at_most'])})
    count=sum(p['joint_gate'] for p in world)
    return {'status':'all_pass' if count==len(world) else 'some_pass' if count else 'none_pass',
            'worlds':world,'passing':count}

def run(data):
    f=json.loads(data)
    x=deepcopy(f); x['contract']['stratum_weights']={'P':'1/3','H':'2/3'}
    y=deepcopy(f); y['contract']['first_visibility']=10
    z=deepcopy(f); z['contract']['previously_explored']=True
    d=deepcopy(f); d['rows'][-1]=d['rows'][-2]
    b=deepcopy(f); b['rows'][-1][3:]=[0,0]
    j=deepcopy(f); j['joint_missing_H4'].append([1,1])
    return {'fixture_sha256':sha256(data).hexdigest(),'results':{
            'original':audit(f),'changed_weight':audit(x),'late_freeze':audit(y),
            'reused':audit(z),'duplicate':audit(d),'invented_observation':audit(b),
            'invented_completion':audit(j),'reordered':audit(dict(f,rows=f['rows'][::-1]))}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--fixture',type=Path,required=True)
    p.add_argument('--new-dir',type=Path,required=True)
    args=p.parse_args()
    args.new_dir.mkdir()
    (args.new_dir/'report.json').write_text(json.dumps(run(args.fixture.read_bytes()),sort_keys=True,indent=2)+'\n',encoding='utf-8')
