from itertools import product
from pathlib import Path
import json,sys

def need(yes):
    if not yes:
        raise ValueError('offline contract witness mismatch')

def pack(track,err=None,l='clipped',i='2',x=None):
    t={'state':track}
    if err is not None:
        t['error']=err
    return {'tracking':t,'limiter':l,'motor_torque_proxy':i,
            'external_load':{'state':'unmeasured' if x is None else 'synthetic_direct','value':x}}

data=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(data)=={'scope','cards','grid'} and data['scope']=='synthetic-contract-only')
need(data['cards']=={
    'plain':pack('outside',2),'ack_only':pack('activation_unproven'),
    'no_accept':pack('acceptance_unproven'),'old_key':pack('identity_mismatch'),
    'early_sample':pack('time_order'),'future_sample':pack('time_order'),'stale':pack('stale'),
    'no_angle':pack('angle_missing'),'tolerance_equal':pack('within',1),
    'limit_equal':pack('outside',2,l='not_clipped'),
    'negative_clip':pack('outside',2,i='-2'),
    'wrong_apply':pack('outside',2,l='inconsistent'),'unknown_limit':pack('outside',2,l='missing'),
    'no_current':pack('outside',2,i=None),'direct_zero':pack('outside',2,x=0),
    'direct_nonzero':pack('outside',2,x=3)})
limit_oracle={-7:(-5,'clipped'),0:(0,'not_clipped'),5:(5,'not_clipped'),7:(5,'clipped')}
truth={}
for q,d,s,a in product(range(8,13),limit_oracle,(-5,0,5),(6,7,8)):
    value,name=limit_oracle[d]
    l=name if s==value else 'inconsistent'
    if a==8:
        out=pack('stale',l=l)
    else:
        out=pack('within' if q in (9,10,11) else 'outside',10-q,l=l)
    truth[','.join(map(str,(q,d,s,a)))]=out
need(data['grid']==truth)
print('16 named cases and 180 independent truth-table cells passed')
