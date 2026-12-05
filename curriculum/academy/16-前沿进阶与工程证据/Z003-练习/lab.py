from argparse import ArgumentParser
from fractions import Fraction as Q
from functools import reduce
from json import dumps
from math import gcd,isqrt,lcm
from pathlib import Path

# Ordered values: mass in g, x and y in mm. Exact artificial point masses.
BASE=((1,2,1),(1,-2,-1),(2,-1,2),(2,1,-2))
CASES=(
 ('slanted','center',(BASE)),
 ('reflected_y_coordinates','center',tuple((m,x,-y) for m,x,y in BASE)),
 ('equal_spread','center',tuple((1,x,y) for m,x,y in BASE)),
 ('near_equal','center',BASE[:2]+((Q(101,100),-1,2),(Q(101,100),1,-2))),
 ('offset_unverified','center',tuple((m,x+1,y) for m,x,y in BASE)),
 ('line_limit','center',((1,2,0),(1,-2,0))),
 ('irrational_gap','center',((1,1,0),(1,-1,0),(1,1,1),(1,-1,-1))),
 ('unknown_origin','unknown',BASE),
 ('negative_mass','center',((1,2,1),(-1,-2,-1))),
)
def root(q):
    a,b=isqrt(q.numerator),isqrt(q.denominator)
    return Q(a,b) if (a*a,b*b)==(q.numerator,q.denominator) else None
def direction(a,b,c,lam):
    u,v=(b,lam-a) if (b or lam-a) else (lam-c,b)
    scale=lcm(u.denominator,v.denominator)
    U,V=int(u*scale),int(v*scale)
    g=gcd(U,V)
    U,V=U//g,V//g
    if U<0 or (not U and V<0): U,V=-U,-V
    return [U,V]
def run_case(k,frame,rows):
    out={'id':k,'status':None,'total_g':None,'matrix_2d':None,'normal_moment':None,
         'gap_squared':None,'in_plane_moments':None,'axis_lines':None,'rank_3d':None}
    if frame!='center':
        out['status']='frame_unverified'
        return out
    rows=[tuple(map(Q,r)) for r in rows]
    if not rows or any(m<0 for m,x,y in rows) or not (total:=sum(m for m,x,y in rows)):
        out['status']='invalid_mass'
        return out
    out['total_g']=str(total)
    if sum(m*x for m,x,y in rows) or sum(m*y for m,x,y in rows):
        out['status']='origin_not_com'
        return out
    a=sum(m*y*y for m,x,y in rows)
    c=sum(m*x*x for m,x,y in rows)
    b=-sum(m*x*y for m,x,y in rows)
    zz=a+c
    g2=(a-c)**2+4*b*b
    out.update(matrix_2d=[[str(a),str(b)],[str(b),str(c)]],normal_moment=str(zz),gap_squared=str(g2))
    rank=int(zz>0)+(2 if a*c>b*b else 1 if zz else 0)
    out['rank_3d']=rank
    g=root(g2)
    if g is None:
        out['status']='irrational_gap_exact_matrix'
    else:
        lo,hi=Q(zz-g,2),Q(zz+g,2)
        out['in_plane_moments']=list(map(str,(lo,hi)))
        if not g:
            out['status']='repeated_in_plane'
        else:
            out['axis_lines']=[direction(a,b,c,z) for z in (lo,hi)]
            out['status']='in_plane_lines'
    return out
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    output={'inertia_unit':'g*mm^2','cases':[run_case(*r) for r in CASES]}
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(output,sort_keys=True,indent=2)+'\n',encoding='utf-8')
