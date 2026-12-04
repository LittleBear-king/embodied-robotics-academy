from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

def grade(*, ack='accepted', key='R7', effective=2, sample=5, seen=6,
          q=8, demand=7, applied=5, iq=4, external=None):
    # All timestamps are already on the same invented clock. No device I/O.
    track={'state':'unresolved'}
    if ack!='accepted':
        track={'state':'acceptance_unproven'}
    elif effective is None:
        track={'state':'activation_unproven'}
    elif key!='R7':
        track={'state':'identity_mismatch'}
    elif not effective<=sample<=seen:
        track={'state':'time_order'}
    elif seen-sample>2:
        track={'state':'stale'}
    elif q is None:
        track={'state':'angle_missing'}
    else:
        err=10-q
        track={'state':'within' if abs(err)<=1 else 'outside','error':err}
    limit='missing' if demand is None or applied is None else 'not_clipped'
    if limit!='missing':
        desired=max(-5,min(5,demand))
        if applied!=desired:
            limit='inconsistent'
        elif desired!=demand:
            limit='clipped'
    estimate=None if iq is None else str(F(iq,2))
    external_status='unmeasured' if external is None else 'synthetic_direct'
    return dict(tracking=track,limiter=limit,motor_torque_proxy=estimate,
                external_load={'state':external_status,'value':external})

cards={
    'plain':{},'ack_only':{'effective':None},'no_accept':{'ack':'received'},
    'old_key':{'key':'R6'},'early_sample':{'sample':1},'future_sample':{'sample':7},
    'stale':{'seen':8},'no_angle':{'q':None},'tolerance_equal':{'q':9},
    'limit_equal':{'demand':5},'negative_clip':{'demand':-7,'applied':-5,'iq':-4},
    'wrong_apply':{'applied':4},'unknown_limit':{'demand':None},
    'no_current':{'iq':None},'direct_zero':{'external':0},'direct_nonzero':{'external':3},
}
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    path=p.parse_args().new_dir
    path.mkdir()
    report={'scope':'synthetic-contract-only','cards':{k:grade(**v) for k,v in cards.items()},
            'grid':{','.join(map(str,(q,d,s,a))):grade(q=q,demand=d,applied=s,seen=a)
                    for q,d,s,a in product((8,9,10,11,12),(-7,0,5,7),(-5,0,5),(6,7,8))}}
    (path/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
