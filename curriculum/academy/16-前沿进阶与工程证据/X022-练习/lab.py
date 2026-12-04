from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

def mean(xs):
    return Q(sum(xs),len(xs))

def var(xs):
    m=mean(xs)
    return mean([(x-m)**2 for x in xs])

def run_worlds(style):
    shifts=list(product((-2,2),repeat=2)) if style=='independent' else [(-2,-2),(2,2)] if style=='shared' else [(-2,2),(2,-2)]
    worlds=[(a+p+1,b+q) for (a,b),(p,q) in product(shifts,product((-1,1),repeat=2))]
    x=[a for a,b in worlds]; y=[b for a,b in worlds]
    d=[a-b for a,b in worlds]
    cov=mean([(a-mean(x))*(b-mean(y)) for a,b in worlds])
    return {'size':len(worlds),'marginal_variance':list(map(str,(var(x),var(y)))),
            'covariance':str(cov),'diff_mean':str(mean(d)),'diff_variance':str(var(d))}

def run():
    a=(2,4,6); b=(1,3,5)
    ds1=[x-y for x,y in zip(a,b)]
    ds2=[x-y for x,y in zip(a,reversed(b))]
    first=(1+0)-(0+2)
    second=(1+2)-(0+0)
    return {'worlds':{s:run_worlds(s) for s in ('shared','independent','opposed')},
           'identity':{'typed':ds1,'reversed':ds2,'means':list(map(str,(mean(ds1),mean(ds2)))),
                       'variances':list(map(str,(var(ds1),var(ds2))))},
           'order':{'first':first,'second':second,'balance':str(mean([first,second]))}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/'report.json').write_text(json.dumps(run(),sort_keys=True,indent=2)+'\n',encoding='utf-8')
