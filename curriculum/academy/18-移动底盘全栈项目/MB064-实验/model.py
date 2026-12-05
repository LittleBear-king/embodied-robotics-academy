from fractions import Fraction as F
from math import floor
from pathlib import Path
import json


def endpoint(local,pose):
    x,y=map(F,local)
    ox,oy,k=pose
    for _ in range(k%4):
        x,y=-y,x
    return F(ox)+x,F(oy)+y


def cell(size,point):
    ij=tuple(map(floor,point))
    return ij if all(0<=i<n for i,n in zip(ij,size)) else None


def check(size,local,poses,*,qualified=True,aligned=True,bounded=True):
    if not qualified:
        return {'state':'unverified_observation'}
    if not aligned:
        return {'state':'unaligned'}
    if not bounded or not poses:
        return {'state':'unknown_candidates'}
    all_cells={cell(size,endpoint(local,p)) for p in poses}
    outside=None in all_cells
    cells=sorted(g for g in all_cells if g is not None)
    state='outside_possible' if outside else 'stable_geometry' if len(cells)==1 else 'ambiguous_geometry'
    return {'state':state,'candidate_cells':cells,'outside':outside}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


def demo(data):
    sz,loc=data['size'],data['endpoint']
    columns=[]
    reports=[]
    for row in data['rows']:
        y=F(row)+F(1,2)
        old=(data['first_x'],y,0)
        biased=(data['shifted_x'],y,0)
        columns+= [cell(sz,endpoint(loc,old)),cell(sz,endpoint(loc,biased))]
        reports.append(check(sz,loc,[old,biased]))
    return {'naive_union':sorted(set(columns)),'candidate_reports':reports,
            'wrong_columns':sum(g[0]!=4 for g in set(columns))}


if __name__=='__main__':
    print(json.dumps(demo(load()),sort_keys=True))
