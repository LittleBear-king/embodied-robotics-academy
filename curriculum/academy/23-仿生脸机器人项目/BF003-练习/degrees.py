#!/usr/bin/env python3
"""Exact local linear educational model, entirely synthetic."""
from fractions import Fraction
import json

def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def rank(rows):
    if not rows:return 0
    matrix=[list(map(Fraction,row)) for row in rows]
    width=len(matrix[0])
    if any(len(row)!=width for row in matrix):raise ValueError('rectangular rows')
    dim=0
    for col in range(width):
        pivot=next((i for i in range(dim,len(matrix)) if matrix[i][col]),None)
        if pivot is None:continue
        matrix[pivot],matrix[dim]=matrix[dim],matrix[pivot]
        div=matrix[dim][col]
        matrix[dim]=[v/div for v in matrix[dim]]
        for i in range(dim+1,len(matrix)):
            t=matrix[i][col]
            matrix[i]=[a-t*b for a,b in zip(matrix[i],matrix[dim],strict=True)]
        dim+=1
    return dim

def stats(constraints, feasible_modes, observation):
    if not feasible_modes:raise ValueError("provide nonempty modes")
    n=len(feasible_modes[0])
    r=rank(constraints)
    physical_dimension=n-r
    if any(len(row)!=n for row in constraints+feasible_modes+observation):
        raise ValueError("coordinate dimension")
    if any(dot(c,u) for c in constraints for u in feasible_modes):
        raise ValueError("proposed drive modes violate the closure")
    reachable=rank(feasible_modes)
    visible_modes=[[dot(h,u) for h in observation] for u in feasible_modes]
    observable=rank(visible_modes)
    return {
        'coordinate_count':n,
        'constraint_rank':r,
        'physical_local_dof':physical_dimension,
        'input_columns':len(feasible_modes),
        'actuated_local_rank':reachable,
        'visible_local_rank':observable,
        'actuated_but_not_separated_by_observation':reachable-observable,
    }

def fixture():
    # x0/x1 carriage shifts; x2 is coupled movement: x2 = x0 + x1.
    # x3 is plausible slack mode unactuated in this toy.
    constraints=[[-1,-1,1,0],[-2,-2,2,0]]
    two=[[1,0,1,0],[0,1,1,0]]
    redundant=[*[u[:] for u in two],[1,1,2,0]]
    one_camera=[[0,0,1,0]]
    two_surface=[[0,0,1,0],[1,-1,0,0]]
    return {
       'two_axes_one_view':stats(constraints,two,one_camera),
       'three_columns_same_rank':stats(constraints,redundant,one_camera),
       'one_more_independent_measure':stats(constraints,redundant,two_surface),
       'two_drives_singular_toy':stats(constraints,[[1,0,1,0],[2,0,2,0]],two_surface),
    }

if __name__=='__main__':
    print(json.dumps(fixture(),sort_keys=True,indent=2))
