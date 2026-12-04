from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
from pathlib import Path
from struct import pack
import json

def card(weights, *, order=('bias','gain'), seed=7, stream='init-only-v1', origin='fresh',
         state='zero', encoding='le'):
    name='<' if encoding=='le' else '>'
    raw=pack(name+'2i',*weights)
    return {'seed':seed,'stream':stream,'origin':origin,'optimizer':state,
            'order':list(order),'encoding':'i32-'+encoding,'shape':[2],
            'bytes_hex':raw.hex(),'sha256':sha256(raw).hexdigest()}

def compare(a,b):
    fields=('origin','optimizer','order','encoding','shape','sha256')
    changes=[k for k in fields if a[k]!=b[k]]
    return {'same_seed':a['seed']==b['seed'],'same_stream':a['stream']==b['stream'],
            'same_bytes':a['sha256']==b['sha256'],'differences':changes,
            'initial_package_match':not changes}

def score(which,weights):
    # Fabricated score; no model, RNG library, training, or policy.
    x,y=weights
    return 10+3*x-y+int(which=='A')

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    w=(2,-1)
    ref=card(w)
    cards={'identical':ref,'offset_stream_changed_values':card((1,2),stream='advance-v1'),
           'same_seed_same_stream_other_bytes':card((-1,2)),
           'different_seed_same_payload':card(w,seed=9),
           'same_values_other_order':card(w,order=('gain','bias')),
           'other_endian':card(w,encoding='be'),
           'restored_optimizer':card(w,state='retained'),
           'checkpoint_origin':card(w,origin='resume')}
    low=(-2,1); high=(2,-1)
    fixed={'A_low':score('A',low),'A_high':score('A',high),'B_low':score('B',low),'B_high':score('B',high)}
    fixed['unmatched_A_low_vs_B_high']=fixed['A_low']-fixed['B_high']
    fixed['paired_differences']=[fixed['A_low']-fixed['B_low'],fixed['A_high']-fixed['B_high']]
    grid={f'{x},{y}':[score('A',(x,y)),score('B',(x,y))] for x,y in product((-2,0,2),(-1,0,1))}
    report={'scope':'synthetic-init-cards-only','cards':cards,
            'comparisons':{k:compare(ref,v) for k,v in cards.items()},'scores':fixed,'grid':grid}
    (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
