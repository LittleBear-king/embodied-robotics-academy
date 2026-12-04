"""Paper fixture only; no hardware, dependencies or external observations."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path

PARAMS=list(product(range(13),repeat=4))
TARGET=(6,2,3,4)
DESIGNS={'single':['00'],'diagonal':['00','11'],'three':['00','01','10'],'full':['00','01','10','11']}

def predict(theta, cell, x):
    a,b,c,d=theta
    u,v=map(int,cell)
    return x*(a+b*u+c*v+d*u*v)

def alternate(theta, cell, x):
    return predict(theta, cell, x)+x*(x-1)*(x-2)*(x-3)

def data():
    cells={}
    for code in DESIGNS['full']:
        rate=1+int(code[1])
        cells[code]={'rate':rate,'points':[[x,2*x//rate,predict(TARGET,code,x)] for x in range(4)]}
    variants={}
    for name,design in DESIGNS.items():
        compatible=[p for p in PARAMS if all(
                     predict(p,k,x)==y for k in design for x,t,y in cells[k]['points'])]
        variants[name]={'used':design,'count':len(compatible),
                        'first':compatible[0],'last':compatible[-1],
                        'predict_11_at_3':sorted({predict(p,'11',3) for p in compatible})}
    return dict(lesson='BF068',synthetic=True,cells=cells,designs=variants,
                rate_effect_at_3=[9,21],direction_effect_at_3=[6,18], interaction_at_3=12,
                full_off_grid={'cell':'11','x':4,'linear':predict(TARGET,'11',4),'alternate':alternate(TARGET,'11',4)},
                uncertain_slopes=[6,9,8,None],
                alternate_same_points=sum(alternate(TARGET,k,x)==y
                                          for k,v in cells.items() for x,t,y in v["points"]))

def main():
    arg=ArgumentParser()
    arg.add_argument('--new-dir',type=Path)
    dest=arg.parse_args().new_dir
    out=json.dumps(data(),sort_keys=True,indent=2)+'\n'
    if dest is None:
        print(out,end='')
    else:
        dest.mkdir()
        (dest/'report.json').write_text(out,encoding='utf-8')

if __name__=='__main__':
    main()
