"""Finite coordinate and constraint audit of a paper label; no model or devices."""
from fractions import Fraction as F
from itertools import product

M = ((-1,0,-1,1,0),(0,-1,0,0,1))


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def lift(x,y,u):
    return x,y,u,x+u,y+1


def residual(q):
    x,y,u,p,z=q
    return p-x-u,z-y-1


def independent_rank(matrix):
    rows = [list(map(F,row)) for row in matrix]
    top=0
    for col in range(len(rows[0])):
        pivot = next((i for i in range(top,len(rows)) if rows[i][col]),None)
        if pivot is None:
            continue
        rows[top],rows[pivot]=rows[pivot],rows[top]
        for i in range(top+1,len(rows)):
            scale=rows[i][col]/rows[top][col]
            rows[i]=[v-scale*w for v,w in zip(rows[i],rows[top],strict=True)]
        top+=1
        if top==len(rows):
            break
    return top


def main():
    base=range(-1,2)
    described={lift(x,y,u) for x,y,u in product(base,repeat=3)}
    checked={(x,y,u,p,z) for x,y,u,p,z in product(base,base,base,range(-2,3),range(3))
             if residual((x,y,u,p,z))==(0,0)}
    need(described==checked and len(checked)==27,"finite set equality")
    rows=M[:2]+(tuple(2*a+b for a,b in zip(*M[:2],strict=True)),)
    need(independent_rank(rows)==2,"dependent row")
    need(residual((1,0,1,1,1))==(-1,0),"single residual witness")
    a,b=lift(0,0,1),lift(1,0,0)
    need(a!=b and a[3:]==b[3:], "same visible marker different description")
    print("finite_descriptions=27 rank=2 chart_free_count=3")
    print("visible="+str(a[3:])+" witness_A="+str(a)+" witness_B="+str(b))
    print("checks=chart_vs_constraint_filter,duplicate_equation,visible_not_unique")

if __name__ == "__main__":
    main()
