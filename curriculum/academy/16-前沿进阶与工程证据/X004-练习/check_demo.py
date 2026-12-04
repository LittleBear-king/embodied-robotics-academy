from hashlib import sha256
from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent initialization evidence mismatch')

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cards','comparisons','scores','grid'})
need(o['scope']=='synthetic-init-cards-only')
oracle={
 'identical':(True,True,True,[]),
 'offset_stream_changed_values':(True,False,False,['sha256']),
 'same_seed_same_stream_other_bytes':(True,True,False,['sha256']),
 'different_seed_same_payload':(False,True,True,[]),
 'same_values_other_order':(True,True,True,['order']),
 'other_endian':(True,True,False,['encoding','sha256']),
 'restored_optimizer':(True,True,True,['optimizer']),
 'checkpoint_origin':(True,True,True,['origin'])}
need(set(o['cards'])==set(oracle))
need(o['comparisons']=={k:{'same_seed':a,'same_stream':b,'same_bytes':c,
                     'differences':d,'initial_package_match':not d} for k,(a,b,c,d) in oracle.items()})
hexes={'identical':'02000000ffffffff','offset_stream_changed_values':'0100000002000000',
       'same_seed_same_stream_other_bytes':'ffffffff02000000','other_endian':'00000002ffffffff'}
for k,v in o['cards'].items():
    raw=bytes.fromhex(hexes.get(k,hexes['identical']))
    need(v['bytes_hex']==raw.hex() and v['sha256']==sha256(raw).hexdigest())
    need(v['shape']==[2] and v['order']==(['gain','bias'] if k=='same_values_other_order' else ['bias','gain']))
need(o['scores']=={'A_low':4,'A_high':18,'B_low':3,'B_high':17,
                   'unmatched_A_low_vs_B_high':-13,'paired_differences':[1,1]})
expected={}
base_table={-2:4,0:10,2:16}
for x,y in product(base_table,(-1,0,1)):
    base=base_table[x]-y
    expected[f'{x},{y}']=[base+1,base]
need(o['grid']==expected)
print('8 identity cards / 9 independent paired-score cells passed')
