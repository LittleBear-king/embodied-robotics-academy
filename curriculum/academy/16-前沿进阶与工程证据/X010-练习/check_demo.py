from math import comb
from pathlib import Path
import json
import sys

r=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
cards={
 'unresolved':('unresolved',['0','1/4']),
 'favorable':('above_in_every_completion',['1/2','3/4']),
 'not_above':('none_strictly_above',['0','0']),
 'wrong_metric':('different_contract',None),
 'wrong_scope':('different_contract',None),
 'too_late':('late_freeze',None),
 'duplicate':('wrong_pair_inventory',None),
 'seen':('exploration_overlap',None)
}
expected={name:({'status':status} if b is None else {'status':status,'bounds':b,'units':4})
          for name,(status,b) in cards.items()}
if r['scenarios'] != expected or r['card'] != {'population':'paper-v1','metric':'first-success',
        'direction':'new-minus-old','margin':'1/8','scope':'base-v1|candidate-v1','identity':'matched-token-v1'}:
    raise SystemExit('contract or scenarios')
# If p known positive and n negative, lower integer sum p-n; upper sum 4-2n.
above = sum(comb(4,n)*sum(comb(4-n,p) for p in range(n+1,5-n)) for n in range(2))
below = sum(comb(4,n)*2**(4-n) for n in range(2,5))
if (above, below) != (31,33) or r['grid'] != {'above_in_every_completion':above,
    'none_strictly_above':below,'unresolved':3**4-above-below}:
    raise SystemExit('multinomial coverage')
print('8 hand cases and 81 grids verified by class-count formula')
