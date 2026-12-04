from argparse import ArgumentParser
from itertools import product
from pathlib import Path
import json

base=(
 ('base',None,'root',(0,0,0)),
 ('bracket','base','fixed',(1,0,0)),
 ('arm','bracket','revolute',(0,2,0)),
 ('cover','arm','fixed',(0,0,1)),
 ('wrist','cover','revolute',(0,3,0)),
 ('tip','wrist','fixed',(0,1,0)),
)
geo=(('paint','cover','visual',(2,0,0)),('grip','tip','collision',(0,0,2)),
     ('witness','wrist','frame',(0,0,1)))

def add(a,b):
    return tuple(x+y for x,y in zip(a,b))

def digest(parts, assets):
    rows={name:(parent,edge,d) for name,parent,edge,d in parts}
    if len(parts)!=len(rows):
        return {'status':'duplicate_part'}
    roots=[k for k,(p,e,_) in rows.items() if p is None and e=='root']
    if len(roots)!=1 or any((p is None)!=(e=='root') for p,e,_ in rows.values()):
        return {'status':'root_contract'}
    if any(p is not None and p not in rows for p,_,_ in rows.values()):
        return {'status':'missing_parent'}
    if any(e not in ('root','fixed','revolute') for _,e,_ in rows.values()):
        return {'status':'unknown_edge'}
    if len({a[0] for a in assets})!=len(assets):
        return {'status':'duplicate_asset'}
    if any(host not in rows or k not in ('visual','collision','frame') for _,host,k,_ in assets):
        return {'status':'asset_contract'}
    groups={}
    anchors={}
    relative={}
    waiting=dict(rows)
    while waiting:
        progressed=False
        for n,(p,e,d) in list(waiting.items()):
            if p is not None and p not in groups:
                continue
            if e=='root':
                groups[n]=n
                relative[n]=(0,0,0)
                anchors[n]=[None,d]
            elif e=='revolute':
                groups[n]=n
                relative[n]=(0,0,0)
                anchors[n]=[groups[p],add(relative[p],d)]
            else:
                groups[n]=groups[p]
                relative[n]=add(relative[p],d)
            del waiting[n]
            progressed=True
        if not progressed:
            return {'status':'cycle_or_detached'}
    owner={n:[groups[n],relative[n]] for n in rows}
    attachment={a:[groups[host],k,add(relative[host],d)] for a,host,k,d in assets}
    return {'status':'paper_tree','parts':owner,'links':anchors,'assets':attachment,'dof':len(anchors)-1}

def change(parts,key,parent=None,edge=None):
    return tuple((n,p if n!=key or parent is None else parent,e if n!=key or edge is None else edge,d)
                 for n,p,e,d in parts)

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    cards={'normal':digest(base,geo),'reverse_input':digest(base[::-1],geo),
           'extra_visual':digest(base,geo+(('decal','base','visual',(1,1,1)),)),
           'broken_root':digest(change(base,'base',edge='fixed'),geo),
           'extra_root':digest(base+(('other',None,'root',(0,0,0)),),geo),
           'duplicate':digest(base+base[:1],geo),
           'orphan':digest(change(base,'cover',parent='lost'),geo),
           'loop':digest(change(base,'bracket',parent='arm'),geo),
           'fake_loop_edge':digest(change(base,'wrist',edge='loop'),geo),
           'missing_owner':digest(base,geo+(('decal','air','visual',(1,1,1)),)),
           'duplicate_asset':digest(base,geo+geo[:1])}
    grid={}
    for x,y,z in product((-1,0,2),repeat=3):
        parts=tuple((n,p,e,({'bracket':(x,0,0),'cover':(0,y,0),'tip':(0,0,z)}).get(n,d)) for n,p,e,d in base)
        grid[','.join(map(str,(x,y,z)))]=digest(parts,geo)
    (out/'report.json').write_text(json.dumps({'scope':'paper-only','cards':cards,'grid':grid},
                       sort_keys=True,indent=2)+'\n',encoding='utf-8')
