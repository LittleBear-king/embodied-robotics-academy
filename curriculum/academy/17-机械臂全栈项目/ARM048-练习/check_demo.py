from itertools import product
from pathlib import Path
import json,sys

keys=('cold-','cold+','hot-','hot+')
def need(ok):
    if not ok:
        raise ValueError('independent factorial audit mismatch')

def expected(b,c,d):
    # Recover all contrasts directly from the known synthetic basis parameters,
    # not by taking any pairwise differences of the program's reported means.
    values=[2-b-c+d,2+b-c-d,2-b+c-d,2+b+c+d]
    return {'status':'balanced_paper_only','counts':dict.fromkeys(keys,2),
            'means':dict(zip(keys,map(str,values))),'within_cell_range':dict.fromkeys(keys,2),
            'thermal_at_minus':str(2*c-2*d),'thermal_at_plus':str(2*c+2*d),
            'branch_gap_cold':str(2*b-2*d),'branch_gap_hot':str(2*b+2*d),
            'thermal_marginal':str(2*c),'branch_marginal':str(2*b),
            'interaction_diff_of_diffs':str(4*d)}

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cards','grid'} and o['scope']=='synthetic-balanced-factorial')
need(o['cards']=={'interaction':expected(3,4,1),'reverse_order':expected(3,4,1),
    'no_interaction':expected(3,4,0),'thermal_only':expected(0,4,0),
    'direction_only':expected(3,0,0),'flat':expected(0,0,0),
    'missing_hot_plus':{'status':'unbalanced','counts':dict(zip(keys,(2,2,2,0)))},
    'two_diagonals':{'status':'unbalanced','counts':dict(zip(keys,(2,0,0,2)))},
    'extra_repeat':{'status':'unbalanced','counts':dict(zip(keys,(3,2,2,2)))},
    'wrong_version':{'status':'wrong_context'},'wrong_task':{'status':'wrong_context'},
    'no_alignment':{'status':'time_unbound'},'repeat_identity':{'status':'duplicate'}})
need(o['grid']=={f'{b},{c},{d}':expected(b,c,d) for b,c,d in product((-2,0,2),repeat=3)})
print('13 named factorial cards and 27 independently decomposed grids passed')
