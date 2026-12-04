from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent paper blinding audit mismatch')

root=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(root)=={'scope','cases','grid','locked_example'} and root['scope']=='synthetic-blinding-only')
center=(1,-2,0,1)
def predicted(order,shift,bias):
    diffs=[z+(shift if a=='A' else -shift)+bias for a,z in zip(order,center)]
    a=order.count('A')
    return {'status':'synthetic_contrast','paired_differences':dict(zip(('K1','K2','K3','K4'),diffs)),
            'A_first':a,'B_first':4-a,'mean':str(F((2*a-4)*shift,4)+bias)}

need(root['cases']=={'balanced_blind':predicted('ABBA',2,0),'swapped_balanced':predicted('BAAB',2,0),
      'all_A_first':predicted('AAAA',2,0),'all_B_first':predicted('BBBB',2,0),
      'balanced_named_bias':predicted('ABBA',2,2),'no_position_bias':predicted('AAAA',0,0),
      'changed_after_lock':{'status':'ledger_changed'},'revealing_field':{'status':'extra_field'},
      'bad_map':{'status':'bad_mapping'}})
need(root['grid']=={f'{o}|{s}|{b}':predicted(o,s,b)
                  for o,s,b in product(('ABBA','BAAB','AAAA','BBBB'),(-2,0,2),(0,2))})
ex=root['locked_example']
payload=json.dumps(ex['rows'],sort_keys=True,separators=(',',':')).encode()
need(sha256(payload).hexdigest()==ex['digest'])
need([(r['code'],r['score'],ex['reveal'][r['code']]) for r in ex['rows']]==[
    ('K1-1',7,'A'),('K1-2',4,'B'),('K2-1',7,'B'),('K2-2',3,'A'),
    ('K3-1',4,'B'),('K3-2',2,'A'),('K4-1',9,'A'),('K4-2',6,'B')])
print('9 named paper-blinding cards / 24 independent bias-grid computations passed')
