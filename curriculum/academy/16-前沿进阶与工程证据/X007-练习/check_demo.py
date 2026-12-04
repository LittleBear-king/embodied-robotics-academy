from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent primary-metric audit mismatch')

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','plan','plan_sha256','cards','paper_sign_grid'} and o['scope']=='synthetic-lock-only')
need(o['plan']=={'version':'paper-P1','primary':'success_delta','direction':'higher',
                 'paired_ids':['A','B','C','D'],'unknown':'interval_keep_denominator','secondary':['latency_delta']})
need(o['plan_sha256']==sha256(json.dumps(o['plan'],sort_keys=True,separators=(',',':')).encode()).hexdigest())
def book(lo,hi):
    return {'status':'locked_comparison','denominator':4,'primary_bounds':[lo,hi],
            'secondary_latency_delta':'1/2','secondary_role':'descriptive_only'}
need(o['cards']=={'planned':book('1/4','1/4'),'unknown':book('0','1/2'),
                  'missing_pair':{'status':'denominator_mismatch'},'metric_switch':{'status':'plan_changed'},
                  'self_locked_alternative':{'status':'different_scope'},'equal_clock':{'status':'timing_unproven'},
                  'after_observation':{'status':'timing_unproven'}})
need(o['paper_sign_grid']=={str(k):{'sequences':8**k,'any_all_positive':str(1-F(7,8)**k)}
                            for k in range(1,5)})
print('7 metric-lock cards / 4 exact independent screen grids passed')
