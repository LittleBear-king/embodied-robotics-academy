from fractions import Fraction as F
from itertools import product

IDS = tuple('abcdefgh')
ROWS = tuple(zip(IDS, (0,1,1,0,0,1,None,0), (1,1,0,0,None,None,1,1)))
# The fictional sealed subtotal says exactly one new success among e and f.
NEED_NEW = 1

def lock(rows):
    keys = [k for k,_,_ in rows]
    if len(keys) != len(set(keys)) or set(keys) != set(IDS):
        raise ValueError('fixed paper manifest mismatch')
    if any(z not in (0,1,None) for r in rows for z in r[1:]):
        raise ValueError('bad paper token')

def enumerate_scores(rows, new_quota):
    missing = [(i,j) for i,(_,a,b) in enumerate(rows) for j,y in enumerate((a,b))
               if y is None]
    scores = set()
    for bits in product((0,1), repeat=len(missing)):
        if new_quota is not None and sum(v for (_,j),v in zip(missing,bits) if j==1) != new_quota:
            continue
        repaired = [[a,b] for _,a,b in rows]
        for (i,j),v in zip(missing,bits):
            repaired[i][j]=v
        scores.add(F(sum(b-a for a,b in repaired),len(rows)))
    if not scores:
        raise ValueError('no completion')
    return scores

def bound_scores(rows, new_quota):
    old_total = sum(a for _,a,_ in rows if a is not None)
    new_total = sum(b for _,_,b in rows if b is not None)
    miss_old = sum(a is None for _,a,_ in rows)
    miss_new = sum(b is None for _,_,b in rows)
    if new_quota is None:
        lo_new,hi_new = 0,miss_new
    elif 0<=new_quota<=miss_new:
        lo_new=hi_new=new_quota
    else:
        raise ValueError('no completion')
    return {F(z,len(rows)) for z in range(new_total-old_total+lo_new-miss_old,
                                          new_total-old_total+hi_new+1)}

def need(x,label):
    if not x:
        raise RuntimeError(label)

lock(ROWS)
scores = enumerate_scores(ROWS,NEED_NEW)
loose = enumerate_scores(ROWS,None)
need(scores == bound_scores(ROWS,NEED_NEW) == {F(1,8),F(1,4)},'quota fixture')
need(loose == bound_scores(ROWS,None) == {F(i,8) for i in range(4)},'loose fixture')
complete = [(a,b) for _,a,b in ROWS if a is not None and b is not None]
need(F(sum(b-a for a,b in complete),len(complete))==F(1,5),'distinct estimand')
need(enumerate_scores(ROWS[::-1],NEED_NEW)==scores,'order')
for wrong in (ROWS+(ROWS[-1],),ROWS[:-1],ROWS[:-1]+(('z',0,1),)):
    try:
        lock(wrong)
    except ValueError:
        pass
    else:
        raise RuntimeError('invalid manifest accepted')
for approach in (enumerate_scores,bound_scores):
    try:
        approach(ROWS,3)
    except ValueError:
        pass
    else:
        raise RuntimeError('infeasible quota accepted')
n=0
for raw in product((0,1,None),repeat=6):
    rows=tuple((i,raw[2*i],raw[2*i+1]) for i in range(3))
    for k in (None,*range(sum(b is None for _,_,b in rows)+1)):
        need(enumerate_scores(rows,k)==bound_scores(rows,k),'finite full-set mismatch')
        n+=1
print('loose / constrained:', sorted(loose), sorted(scores))
print('complete-case mean: 1/5')
print('exact finite checks:',n)
weighted, directional = set(), set()
for e_new,g_old in product((0,1),repeat=2):
    repaired = tuple(
        (id_,g_old if id_=='g' else a,
         e_new if id_=='e' else 1-e_new if id_=='f' else b)
        for id_,a,b in ROWS
    )
    weighted.add(F(sum((2 if id_=='e' else 1)*(b-a) for id_,a,b in repaired),9))
    directional.add((sum(b>a for _,a,b in repaired),sum(b<a for _,a,b in repaired)))
need(weighted=={F(1,9),F(2,9),F(1,3)},'separate weighted estimand')
need(directional=={(2,1),(3,1),(3,2),(4,2)},'directional joint possibilities')
print('weighted sensitivity / joint counts:', sorted(weighted),sorted(directional))
