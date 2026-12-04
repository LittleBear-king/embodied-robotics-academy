from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json

training=(('train-A',-1,-1),('train-B',0,0),('train-C',1,1))

def line(rows):
    xs=[F(x) for _,x,_ in rows]; ys=[F(y) for _,_,y in rows]
    xm=F(sum(xs),len(xs)); ym=F(sum(ys),len(ys))
    spread=sum((x-xm)**2 for x in xs)
    if not spread:
        return None
    b=sum((x-xm)*(y-ym) for x,y in zip(xs,ys))/spread
    return ym-b*xm,b

def point(model, x, truth):
    a,b=model
    pred=a+b*x
    radius=F(1,10)+abs(x)*F(1,5)
    return {'x':str(x),'prediction':str(pred),'residual':str(pred-truth),
            'zone':'outside' if abs(x)>1 else 'inside_or_boundary',
            'param_box_radius':str(radius)}

def evaluate(rows, validation):
    keys={key for key,_,_ in rows}
    val_keys={key for key,_,_ in validation}
    if len(keys)!=len(rows) or len(val_keys)!=len(validation):
        return {'status':'duplicate'}
    if keys&val_keys:
        return {'status':'source_overlap'}
    model=line(rows)
    if model is None:
        return {'status':'fit_unidentifiable'}
    fit=[point(model,F(x),F(y)) for _,x,y in rows]
    hold=[point(model,F(x),F(y)) for _,x,y in validation]
    return {'status':'synthetic_summary','line':list(map(str,model)),
            'fit_residuals':[r['residual'] for r in fit],
            'validation':hold,'geometry_safe_range':'unclaimed'}

def data(c, values):
    return [(f'val-{i}',x,x+c*(x**3-x)) for i,x in enumerate(map(F,values))]

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    signs=(F(-1,2),F(1,2),F(2))
    cards={'exact_linear':evaluate(training,data(0,signs)),
           'hidden_curvature':evaluate(training,data(1,signs)),
           'reverse_curvature':evaluate(training,data(-1,signs)),
           'only_training_grid_validate':evaluate(training,data(1,(-1,0,1))),
           'leakage':evaluate(training,(training[0],)),
           'duplicate':evaluate(training,data(0,(0,))+data(1,(0,))),
           'unidentifiable':evaluate((('a',0,1),('b',0,2)),data(0,signs)),
           'shifted_training':evaluate((('a',-1,0),('b',0,1),('c',1,2)),data(0,signs))}
    grid={f'{c}|{x}':evaluate(training,data(c,(x,)))['validation'][0]
          for c,x in product((-2,0,2),tuple(F(i,2) for i in range(-4,5)))}
    (d/'report.json').write_text(json.dumps({'scope':'synthetic-only','cards':cards,'grid':grid},
                      sort_keys=True,indent=2)+'\n',encoding='utf-8')
