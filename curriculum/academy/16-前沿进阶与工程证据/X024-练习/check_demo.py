import json
from pathlib import Path
import sys

# Additive independently sampled row: mean variance 4/2, col: 1/2.
# Interaction term 2*row_signed_mean*col_signed_mean: both squared means E=1/2.
def doc(m,v,s,n):
    return dict(mean=str(m),variance=v,support=list(map(str,s)),worlds=n)
target={
 'additive':{'crossed':doc(3,'5/2',range(7),16),'row_only':doc(3,'2',(1,3,5),4),
             'col_only':doc(3,'1/2',(2,3,4),4),'cells_naive':doc(3,'5/4',
             [str(k//2) if k%2==0 else f'{k}/2' for k in range(13)],256)},
 'interaction':{'crossed':doc(2,'1',(0,2,4),16),'row_only':doc(2,'0',(2,),4),
                'col_only':doc(2,'0',(2,),4),'cells_naive':doc(2,'1',range(5),256)},
 'sparse':{'missing_per_world':{'0':2,'2':12,'4':2},'full_target_bounds':['3/2','9/2']}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=target:
    raise SystemExit(f'paper crossed-resampling check: {actual}')
print('eight mode comparisons and 16 sparse worlds verified by independent component algebra')
