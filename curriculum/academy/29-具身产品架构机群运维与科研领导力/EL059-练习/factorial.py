import csv
import json
from fractions import Fraction

from pathlib import Path

CELLS={(0,0),(1,0),(0,1),(1,1)}


def load():
    with Path(__file__).with_name('four_cells.csv').open(newline='', encoding='utf-8') as f:
        src=list(csv.reader(f))
    if not src or src[0]!=['block','a','b','paper_score']:
        raise ValueError('fixture schema')
    rows=[(k,int(a),int(b),int(v)) for k,a,b,v in src[1:]]
    if ({r[0] for r in rows}!={'dawn','later'} or len({r[:3] for r in rows})!=len(rows)
         or any((a,b) not in CELLS or not 0<=v<=100 for _,a,b,v in rows)):
        raise ValueError('invalid grouping or score')
    return rows


def paper(rows):
    means={}
    for a,b in sorted(CELLS):
        found=[(blk,s) for blk,x,y,s in rows if (x,y)==(a,b)]
        if {blk for blk,_ in found}=={'dawn','later'}:
            means[(a,b)]=Fraction(sum(s for _,s in found),len(found))
    if means.keys()!=CELLS:
        return None,means
    m00,m01,m10,m11=(means[k] for k in sorted(CELLS))
    return (m00,m10-m00,m01-m00,m11-m10-m01+m00),means


def echelon(matrix, ncols):
    av = [list(map(Fraction, row)) for row in matrix]
    rank = 0
    for col in range(ncols):
        pivot = next((i for i in range(rank, len(av)) if av[i][col]), None)
        if pivot is None:
            continue
        av[rank], av[pivot] = av[pivot], av[rank]
        value = av[rank][col]
        av[rank] = [x/value for x in av[rank]]
        for i, row in enumerate(av):
            if i != rank:
                av[i] = [x-row[col]*y for x,y in zip(row,av[rank],strict=True)]
        rank += 1
    return rank, av


def lm(rows):
    x = [(1,a,b,a*b) for _,a,b,_ in rows]
    y = [v for _,_,_,v in rows]
    rank, _ = echelon(x, 4)
    blocks = {(a,b): {tag for tag,x0,x1,_ in rows if (x0,x1)==(a,b)} for a,b in CELLS}
    complete = all(v == {"dawn","later"} for v in blocks.values())
    if rank < 4 or not complete:
        return rank,None,x
    transpose = tuple(zip(*x,strict=True))
    dot = lambda u,v: sum(a*b for a,b in zip(u,v,strict=True))
    normal = [[*(dot(u,v) for v in transpose), dot(u,y)] for u in transpose]
    _, reduced = echelon(normal,4)
    return rank,tuple(r[-1] for r in reduced),x


def predicted(design, beta):
    return [sum(a*b for a,b in zip(row,beta,strict=True)) for row in design]


def need(x,msg):
    if not x:
        raise RuntimeError(msg)


def main():
    rows=load()
    co, means=paper(rows)
    rank, answer, _=lm(rows)
    need(co==(50,10,4,16) and rank==4 and answer==co, 'hand contrast')
    need(paper(rows[::-1])==(co,means), 'no order effect')
    missing=[r for r in rows if r[1:3]!=(1,1)]
    m, _=paper(missing)
    rank, no_answer, design=lm(missing)
    need(m is None and rank==3 and no_answer is None, 'missing interaction')
    base=(50,10,4,0)
    alternate=(50,10,4,16)
    need(predicted(design,base)==predicted(design,alternate), 'missing row alias')
    meaning_gap=[r for r in rows if not (r[0]=='later' and r[1:3]==(1,1))]
    remaining_rank, unsafe, _=lm(meaning_gap)
    need(remaining_rank==4 and unsafe is None and paper(meaning_gap)[0] is None,
         'rank is not common block coverage')
    shifted = [(tag,a,b,v+(6 if tag=="later" else -4)) for tag,a,b,v in rows]
    need(paper(shifted)[0]==(51,10,4,16)==lm(shifted)[1],
         "shared block shifts only affect the intercept")
    need((means[1,1]-means[0,1], means[1,1]-means[1,0])==(26,20),
         "simple contrasts at factor level one")
    need((Fraction(10+26,2),Fraction(4+20,2))==(18,12),
         "equal-weight main contrasts")
    print(json.dumps({'synthetic':True,'execution_connected':False,
                      'means':{f'{a}{b}':str(v) for (a,b),v in means.items()},
                      'contrast':list(map(str,co)),'missing_cell_rank':int(rank),
                      'missing_interaction':None,'possible_missing_means':[64,80],
                      'rank4_but_common_block_missing':True},sort_keys=True))


if __name__ == '__main__':
    main()
