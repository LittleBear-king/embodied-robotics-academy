import json
from pathlib import Path
import sys
from math import comb
from fractions import Fraction as Q

# K_n distribution counts independently using binomial coefficients.
def binary(n,blocks):
    def cut(p):
        return next(str(Q(4*k,n)) for k in range(n+1)
                    if Q(sum(comb(n,j) for j in range(k+1)),2**n)>=p)
    return {'mean':'2','variance':str(Q(4,n)),'q05_q95':[cut(Q(1,20)),cut(Q(19,20))],
            'distinct_totals':n+1,'candidate_blocks':blocks}

def constant(blocks):
    return {'mean':'2','variance':'0','q05_q95':['2','2'],'distinct_totals':1,
            'candidate_blocks':blocks}

target={'plain':{'1':binary(8,8),'2':binary(4,4),'3':{'status':'incompatible_length'},
                 '4':constant(2),'8':constant(1)},
        'shifted_plain_2':constant(4),'circular_2':binary(8,8)}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=target:
    raise SystemExit(f'block length witness: {actual}')
print('7 block cases, binomial checks, phase shift and circular moment equivalence verified')
