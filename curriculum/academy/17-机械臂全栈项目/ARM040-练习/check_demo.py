from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent audit matrix mismatch')

def packet(decision='paper_pass',**patch):
    t=dict.fromkeys(('fit_clearance','hold_margin','duty_margin','bus_wait',
                     'supply_margin','feedback_trace','outage_trace'),'pass')
    t.update(patch)
    return {'decision':decision,'rows':t,'real_procurement_authority':'none'}

expected={'all':packet(),'fit_equal':packet(),'fit_fail':packet('paper_reject',fit_clearance='fail'),
          'wait_equal':packet(),'wait_fail':packet('paper_reject',bus_wait='fail'),
          'missing_duty':packet('pending',duty_margin='unknown'),
          'null_duty':packet('pending',duty_margin='unknown'),
          'conflict':packet('pending',hold_margin='conflict'),'duplicate':packet(),
          'wrong_method':packet('pending',outage_trace='unknown'),
          'wrong_era':packet('pending',feedback_trace='unknown'),
          'wrong_unit':packet('pending',bus_wait='unknown'),
          'wrong_ver':packet('pending',duty_margin='unknown'),
          'known_no_outage_trace':packet('paper_reject',outage_trace='fail'),
          'fail_with_missing':packet('paper_reject',fit_clearance='fail',outage_trace='unknown')}
o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cards','grid'} and o['scope']=='synthetic-course-only')
need(o['cards']==expected)
label=dict(zip('PFUX',('pass','fail','unknown','conflict')))
g={}
for a,b,c in product(label,repeat=3):
    key=a+b+c
    decision=('paper_pass' if key=='PPP' else
              'pending' if set(key)<=set('PUX') else 'paper_reject')
    g[key]=packet(decision,fit_clearance=label[a],duty_margin=label[b],bus_wait=label[c])
need(o['grid']==g)
need(sum(r['decision']=='paper_reject' for r in g.values())==37)
need(sum(r['decision']=='pending' for r in g.values())==26)
print('15 named cards and 64 independent decision-matrix checks passed')
