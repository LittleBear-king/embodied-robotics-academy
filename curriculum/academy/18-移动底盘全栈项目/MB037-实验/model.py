from fractions import Fraction as F
from pathlib import Path
import json

SCALE={'travel':{'m':F(1),'mm':F(1,1000)},'yaw':{'rad':F(1),'mrad':F(1,1000)}}

def design(card):
    B=F(card['track_m'])
    if B<=0: raise ValueError('positive track')
    rows=[]
    for kind,l,r,y,sigma,unit in card['samples']:
        try: k=SCALE[kind][unit]
        except KeyError as err: raise ValueError('unit/type mismatch') from err
        l,r,y,sigma=map(F,(l,r,y,sigma))
        if sigma<=0: raise ValueError('positive uncertainty')
        x,z=(l/2,r/2) if kind=='travel' else (-l/B,r/B)
        rows.append((x,z,k*y,k*sigma))
    return rows

def fit(rows):
    rows=list(rows)
    if any(q<=0 for _,_,_,q in rows): raise ValueError('positive uncertainty')
    aa=ab=bb=ay=by=F(0)
    for a,b,y,q in rows:
        w=1/(q*q)
        aa+=w*a*a
        ab+=w*a*b
        bb+=w*b*b
        ay+=w*a*y
        by+=w*b*y
    det=aa*bb-ab*ab
    if not det: return ('underdetermined',None,(),None)
    x,z=(ay*bb-by*ab)/det,(aa*by-ab*ay)/det
    residuals=tuple((y-a*x-b*z)/q for a,b,y,q in rows)
    return ('fit' if min(x,z)>0 else 'domain_fail',(x,z),residuals,sum(r*r for r in residuals))

if __name__=='__main__':
    cards=json.loads(Path(__file__).with_name('cases.json').read_text())
    for k,c in cards.items():
        label,p,r,j=fit(design(c))
        print(k,label,','.join(map(str,p or ())),','.join(map(str,r)),j)
