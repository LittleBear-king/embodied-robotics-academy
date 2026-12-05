from argparse import ArgumentParser
from itertools import product
from json import dumps
from pathlib import Path

AXES=('artifact','computation','target')
CLAIMS={'same_package':(1,1,0),'independent_recompute':(1,2,0),'new_condition':(1,2,2)}
# For each axis a set of compatible levels, not probabilities.
CARDS=(
 ('package_only','v1',('1','0','0'),0),
 ('owner_many','v1',('1','1','0'),50),
 ('independent_same_data','v1',('1','2','0'),1),
 ('new_condition_weak_path','v1',('1','1','2'),2),
 ('full_paper_chain','v1',('2','2','2'),2),
 ('heldout_unsettled','v1',('1','2','12'),2),
 ('artifact_target_tradeoff','v1',('2','2','0'),1),
 ('boundary_not_exercised','v1',('2','12','0'),1),
 ('wrong_scope','v2',('2','2','2'),4),
 ('invalid_no_level','v1',('2','','2'),4),
)
def bounds(card):
    id,scope,cells,replays=card
    out={'id':id,'scope':scope,'reported_owner_runs':replays,'bounds':None,'claims':None,'status':None}
    if scope!='v1':
        out['status']='incomparable'
        return out
    if len(cells)!=len(AXES) or any(not c or len(set(c))!=len(c) or not set(c)<=set('012') for c in cells):
        out['status']='invalid'
        return out
    profiles=list(product(*(tuple(map(int,x)) for x in cells)))
    out['bounds']=[[min(axis),max(axis)] for axis in zip(*profiles)]
    out['claims']={}
    for key, req in CLAIMS.items():
        states={all(x>=r for x,r in zip(p,req)) for p in profiles}
        out['claims'][key]='supported' if states=={True} else 'unsupported' if states=={False} else 'unresolved'
    out['status']='qualified_input'
    return out

def strength(x,y):
    if x['status']!='qualified_input' or y['status']!='qualified_input' or x['scope']!=y['scope']:
        return 'incomparable_scope'
    greater=all(a[0]>=b[1] for a,b in zip(x['bounds'],y['bounds']))
    lesser=all(b[0]>=a[1] for a,b in zip(x['bounds'],y['bounds']))
    if greater and lesser: return 'certain_equal'
    if greater: return 'left_no_weaker'
    if lesser: return 'right_no_weaker'
    return 'no_certain_order'

def whole():
    cards=[bounds(c) for c in CARDS]
    pairs=((2,3),(2,1),(2,8),(4,6),(6,7),(5,3),(1,1))
    return {'cards':cards,
            'pairs':[[cards[i]['id'],cards[j]['id'],strength(cards[i],cards[j])] for i,j in pairs]}
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    result=whole()
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
