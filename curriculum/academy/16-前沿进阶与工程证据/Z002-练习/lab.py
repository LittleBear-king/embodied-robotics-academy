from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from json import dumps
from pathlib import Path

# Deliberately synthetic leaf IDs and coordinates. No geometry or device input.
R='table-v1'
PINS=frozenset(('base','tray','slider','card'))
M={'g':Q(1),'kg':Q(1000)}
X={'mm':Q(1),'cm':Q(10),'m':Q(1000)}
def row(key, mass, x, y, massunit='g', dist='mm', frame=R, role='mass'):
    return (key, mass, massunit, x, y, dist, frame, role)
BASE=(row('base',(400,),0,0),row('tray',('1/5',),1,0,'kg','cm'),
      row('slider',(100,),20,10),row('card',(100,),30,-10))
CASES=(
 ('baseline',BASE),
 ('vis_mesh_ignored',BASE+(row('card',(100,),30,-10,role='visual'),)),
 ('slider_moves',BASE[:2]+(row('slider',(100,),40,10),)+BASE[3:]),
 ('candidate_card_mass',BASE[:3]+(row('card',(0,100),30,-10),)),
 ('unknown_card_mass',BASE[:3]+(row('card',None,30,-10),)),
 ('missing_card',BASE[:3]),
 ('extra_parent',BASE+(row('module',(300,),20,0),)),
 ('duplicated_card',BASE+(BASE[3],)),
 ('bad_frame',BASE[:3]+(row('card',(100,),30,-10,frame='local-v1'),)),
 ('bad_unit',BASE[:3]+(row('card',(100,),30,-10,massunit='oz'),)),
 ('negative_mass',BASE[:3]+(row('card',(-100,),30,-10),)),
 ('origin_rebased_values',tuple(row(k,tuple(Q(v)*M[mu] for v in ma),Q(a)*X[pu]-10,Q(b)*X[pu],frame="rebased-v1")
                              for k,ma,mu,a,b,pu,fr,role in BASE),"rebased-v1"),
)
def summarize(case):
    name,rows,*frame=case
    expected_frame=frame[0] if frame else R
    out={'case':name,'status':None,'points':None,'ignored_visuals':sum(r[-1]=='visual' for r in rows)}
    a=[r for r in rows if r[-1]=='mass']
    if any(r[-1] not in ('mass','visual') for r in rows) or len(set(r[0] for r in a))!=len(a):
        out['status']='invalid_identity'
    elif set(r[0] for r in a)-PINS:
        out['status']='unexpected_member'
    elif PINS-set(r[0] for r in a):
        out['status']='missing_member'
    elif any(r[-2]!=expected_frame for r in a):
        out['status']='wrong_frame'
    elif any(r[2] not in M or r[5] not in X for r in a):
        out['status']='wrong_unit'
    elif any(r[1] is None for r in a):
        out['status']='mass_unknown'
    else:
        components=[]
        for _,values,mu,x,y,unit,_,_ in a:
            options=tuple(Q(v)*M[mu] for v in values)
            if not options or any(t<0 for t in options):
                out['status']='invalid_mass'
                return out
            components.append((options,Q(x)*X[unit],Q(y)*X[unit]))
        points=set()
        for ms in product(*(c[0] for c in components)):
            total=sum(ms)
            if not total:
                out['status']='undefined_com'
                return out
            mx=sum(t*c[1] for t,c in zip(ms,components))
            my=sum(t*c[2] for t,c in zip(ms,components))
            points.add((total,mx,my,mx/total,my/total))
        out['points']=[list(map(str,p)) for p in sorted(points)]
        out['status']='exact_paper' if len(points)==1 else 'finite_candidates'
    return out

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    cards=[summarize(c) for c in CASES]
    out={'columns':['mass_g','moment_x_g_mm','moment_y_g_mm','com_x_mm','com_y_mm'],
         'cards':cards,'status_counts':dict(Counter(c['status'] for c in cards))}
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf-8')
