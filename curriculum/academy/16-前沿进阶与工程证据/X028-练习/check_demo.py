from fractions import Fraction as Q
from math import factorial
from itertools import product
from pathlib import Path
import json
import sys

# BH all-null nonrejection: for four ranks, at most j-1 entries at ranks <= j
# for every j in {1,2,3,4}. Enumerate multinomial cell counts with last bin weight 12.
safe=0
for b in product(range(5),repeat=4):
    if any(sum(b[:j])>=j for j in range(1,5)):
        continue
    last=4-sum(b)
    denom=factorial(last)
    for cell in b:
        denom*=factorial(cell)
    safe+=factorial(4)//denom*12**last

def both(f):
    return dict(fwer=str(f),fdr=str(f))
def mixed(weight1,weight2):
    return {'fwer':str(Q(weight1+weight2,256)),
            'fdr':str(Q(weight1,256*3)+Q(weight2,256*2))}
n=16**4
target={'null_iid':{'worlds':n,'methods':{
            'raw':both(1-Q(12,16)**4),'bonferroni':both(1-Q(15,16)**4),
            'holm':both(1-Q(15,16)**4),'bh':both(Q(n-safe,n))}},
        'null_shared':{'worlds':16,'methods':{'raw':both(Q(1,4)),'bonferroni':both(Q(1,16)),
                                              'holm':both(Q(1,16)),'bh':both(Q(1,4))}},
        'mixed':{'worlds':256,'methods':{'raw':mixed(96,16),'bonferroni':mixed(30,1),
                                        'holm':mixed(48,12),'bh':mixed(72,16)}},
        'step_trace':{'raw':[0,1,2],'bonferroni':[0],'holm':[0],'bh':[0,1,2]}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if safe!=49152 or actual!=target:
    raise SystemExit(f'paper multiplicity algebra: {actual}')
print('independent family complement, shared-rank case, mixed-truth FDP weights and step trace verified')
