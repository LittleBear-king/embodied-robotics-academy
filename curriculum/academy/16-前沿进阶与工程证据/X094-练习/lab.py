from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from json import dumps
from pathlib import Path

# Base domain fit and selection are both exposed.
EXPOSED=(('root-a',(0,0)),('root-b',(0,1)),('root-c',(1,0)))
def card(id,root,cell,revision='v1',access='sealed',registered=True):
    return (id,root,cell,revision,access,registered)
CARDS=(
 card('new_root_in_domain','root-d',(0,0)),
 card('known_levels_new_pair','root-e',(1,1)),
 card('single_new_left','root-f',(2,0)),
 card('single_new_right','root-g',(0,2)),
 card('two_new_levels','root-h',(2,2)),
 card('reencoded_root','root-a',(1,1)),
 card('exposed_in_preview','root-i',(1,1),access='viewed'),
 card('unresolved_ancestry',None,(1,1)),
 card('duplicate_selection_alias','root-c',(0,2)),
 card('changed_revision','root-j',(1,1),revision='v2'),
 card('posthoc','root-k',(1,1),registered=False),
 card('invalid_factor','root-l',(3,0)),
 card('unknown_access','root-m',(1,1),access=None),
)

def domain(cell, seen):
    flags=tuple(x not in p for x,p in zip(cell,zip(*seen)))
    if cell in seen: return 'new_root_only'
    if not any(flags): return 'new_combination'
    return 'new_both_axes' if all(flags) else 'new_left_axis' if flags[0] else 'new_right_axis'

def audit(r, exposed=EXPOSED):
    id,root,cell,rev,access,registered=r
    out={'id':id,'eligibility':None,'scope':None}
    if len(cell)!=2 or any(type(v) is not int or v not in (0,1,2) for v in cell):
        out['eligibility']='invalid'
    elif rev!='v1':
        out['eligibility']='different_contract'
    elif root in {r for r,_ in exposed} or access=='viewed':
        out['eligibility']='exposed'
    elif not registered:
        out['eligibility']='exploratory'
    elif root is None or access!='sealed':
        out['eligibility']='unresolved'
    else:
        out['eligibility']='eligible'
        out['scope']=domain(cell,{c for _,c in exposed})
    return out

def example():
    # Entirely invented paired signed differences; repeated records nested in task roots.
    cells={'seen_levels_pair':{'e':(1,1,1),'n':(-1,)},
           'new_left':{'f':(0,),'o':(-1,)}}
    scores={}
    for key, roots in cells.items():
        items=[v for arr in roots.values() for v in arr]
        means=[Q(sum(v),len(v)) for v in roots.values()]
        scores[key]={'items':len(items),'roots':len(roots),
                     'row_mean':str(Q(sum(items),len(items))),
                     'root_mean':str(sum(means)/len(means))}
    return scores

def whole():
    cards=[audit(r) for r in CARDS]
    return {'cards':cards,'counts':dict(Counter(r['eligibility'] for r in cards)),
            'paired_arithmetic_separate_demo':example()}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    result=whole()
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
