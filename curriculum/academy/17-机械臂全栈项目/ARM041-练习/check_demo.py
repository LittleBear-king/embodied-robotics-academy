from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent component and pose audit mismatch')

def straight(bracket,cover,tip):
    a,b,c=bracket
    i,j,k=cover
    u,v,w=tip
    return {'status':'paper_tree','dof':2,
            'parts':{'base':['base',[0,0,0]],'bracket':['base',[a,b,c]],
                     'arm':['arm',[0,0,0]],'cover':['arm',[i,j,k]],
                     'wrist':['wrist',[0,0,0]],'tip':['wrist',[u,v,w]]},
            'links':{'base':[None,[0,0,0]],'arm':['base',[a,b+2,c]],
                     'wrist':['arm',[i,j+3,k]]},
            'assets':{'paint':['arm','visual',[i+2,j,k]],'grip':['wrist','collision',[u,v,w+2]],
                      'witness':['wrist','frame',[0,0,1]]}}

def world_check(row, expected):
    links=row['links']
    def global_pos(n):
        axes=[0,0,0]
        while n is not None:
            n,p=links[n]
            for i in range(3):
                axes[i]+=p[i]
        return axes
    for asset,answer in expected.items():
        owner,_,offset=row['assets'][asset]
        need([a+b for a,b in zip(global_pos(owner),offset)]==answer)

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cards','grid'} and o['scope']=='paper-only')
baseline=straight((1,0,0),(0,0,1),(0,1,0))
extra=straight((1,0,0),(0,0,1),(0,1,0))
extra['assets']['decal']=['base','visual',[1,1,1]]
expected={'normal':baseline,'reverse_input':baseline,'extra_visual':extra}
expected.update({k:{'status':v} for k,v in {'broken_root':'root_contract','extra_root':'root_contract',
                 'duplicate':'duplicate_part','orphan':'missing_parent','loop':'cycle_or_detached',
                 'fake_loop_edge':'unknown_edge','missing_owner':'asset_contract',
                 'duplicate_asset':'duplicate_asset'}.items()})
need(o['cards']==expected)
world_check(o['cards']['normal'],{'paint':[3,2,1],'grip':[1,6,3],'witness':[1,5,2]})
grid={','.join(map(str,v)):v for v in product((-1,0,2),repeat=3)}
need(set(o['grid'])==set(grid))
for index,(x,y,z) in grid.items():
    row=o['grid'][index]
    need(row==straight((x,0,0),(0,y,0),(0,0,z)))
    world_check(row,{'paint':[x+2,2+y,0],'grip':[x,5+y,z+2],'witness':[x,5+y,1]})
print('11 named cases and 27 independent offset/tree checks passed')
