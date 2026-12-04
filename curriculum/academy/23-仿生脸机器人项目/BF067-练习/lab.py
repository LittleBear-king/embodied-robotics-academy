"""BF067: synthetic rows; no graphics, simulator, CAD or I/O devices."""
from argparse import ArgumentParser
import json
from pathlib import Path

BASE = ((0,0),(4,0),(0,3),(2,1))  # A B C M
PULL = ((0,0),(0,2),(0,0))       # common prescribed anchor displacements
IDS = ('A','B','C','M')
EDGES = ((0,1),(0,2),(1,2),(0,3),(1,3),(2,3))
STRETCH = ((0,0),(4,2),(0,3),(2,2))

def vec(fn, ps):
    return tuple(fn(x,y) if x is not None else (None,None) for x,y in ps)

def lengths(ps):
    return [None if any(v is None for p in (ps[i],ps[j]) for v in p)
            else sum((a-b)**2 for a,b in zip(ps[i],ps[j])) for i,j in EDGES]

def area(ps):
    (x,y),(u,v),(w,z) = ps[:3]
    return (u-x)*(z-y)-(v-y)*(w-x)

def row(name, model, drawing, mark, provenance='observed_model_v1'):
    prior = lengths(BASE)
    after = lengths(model)
    changed = [IDS[i]+IDS[j] for (i,j),a,b in zip(EDGES,prior,after)
               if b is not None and a!=b]
    if provenance != 'observed_model_v1':
        status = 'wrong_layer'
    elif changed:
        status = 'distance_changed'
    elif None in after:
        status = 'unknown_missing'
    elif area(model) != area(BASE):
        status = 'orientation_changed'
    else:
        status = 'metric_preserved_sample'
    return dict(id=name, nodes=model, drawn_nodes=drawing, marker_delta=mark,
                source=provenance, model_d2=after, drawn_d2=lengths(drawing),
                changed_edges=changed if provenance=='observed_model_v1' else [],
                verdict=status)

def snapshot():
    shift = vec(lambda x,y:(x+2,y+1),BASE)
    rotate = vec(lambda x,y:(-y+5,x-2),BASE)
    mirror = vec(lambda x,y:(-x,y),BASE)
    scaled = vec(lambda x,y:(2*x,y),BASE)
    interior = BASE[:3]+((2,2),)
    missing = BASE[:3]+((None,None),)
    partial = STRETCH[:3]+((None,None),)
    shear = ((0,0),(4,0),(3,0),(2,1))
    return dict(lesson='BF067', synthetic=True, unit='abstract_L',
                command_anchor_delta=PULL, rest=BASE, node_ids=IDS, pairs=['AB','AC','BC','AM','BM','CM'],
                cases=[
        row('rigid_locked',BASE,BASE,(0,2)),
        row('rigid_shift',shift,shift,(2,1)),
        row('rigid_turn',rotate,rotate,(1,2)),
        row('deform_visible',STRETCH,STRETCH,(0,2)),
        row('render_twin',BASE,STRETCH,(0,2)),
        row('render_scale',BASE,scaled,(0,2)),
        row('deform_hidden',STRETCH,BASE,(0,2)),
        row('inner_only',interior,interior,(0,0)),
        row('missing_middle',missing,BASE,(0,2)),
        row('partial_witness',partial,STRETCH,(0,2)),
        row('mirror',mirror,mirror,(0,2)),
        row('two_edges_trap',shear,shear,(0,2)),
        row('wrong_layer',STRETCH,STRETCH,(0,2),'renderer_not_model')])

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    args=p.parse_args()
    data=json.dumps(snapshot(), indent=2, sort_keys=True)+'\n'
    if args.new_dir:
        args.new_dir.mkdir()
        (args.new_dir/'report.json').write_text(data,encoding='utf-8')
    else:
        print(data,end='')

if __name__=='__main__':
    main()
