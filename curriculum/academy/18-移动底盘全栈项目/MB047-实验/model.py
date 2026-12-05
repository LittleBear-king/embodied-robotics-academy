from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import json

def paired(card):
    B={}
    H={}
    for source,be,n,b in card['board']:
        k=(source,be,n)
        if k in B:raise ValueError('duplicate board')
        B[k]=F(b)
    for source,be,n,he,t,lo,hi in card['host']:
        k=(source,be,n)
        if k in H:raise ValueError('ambiguous host')
        H[k]=(he,t,lo,hi)
    if not B or B.keys()!=H.keys(): raise ValueError('unpaired identity')
    if len({key[:2] for key in B})!=1 or len({v[0] for v in H.values()})!=1:
        raise ValueError('separate clock eras required')
    if any(v[2] is None or v[3] is None for v in H.values()):return None
    out=[]
    for key in sorted(B):
        _,t,l,h=H[key]
        t,l,h=map(F,(t,l,h))
        if not 0<=l<=h:raise ValueError('delay bounds')
        out.append((B[key],t-h,t-l))
    return out

def window(bands,rate,query):
    amin,amax=map(F,rate)
    if not 0<amin<=amax:raise ValueError('positive rate')
    if bands is None:return 'unknown_delay',None
    if not bands:raise ValueError('empty bands')
    # Columns are rate and offset, inclusive half planes.
    C=[(F(1),F(0),amax),(F(-1),F(0),-amin)]
    for b,l,h in bands:
        b,l,h=map(F,(b,l,h))
        C.extend(((b,F(1),h),(-b,F(-1),-l)))
    U=[]
    for (x,y,z),(p,q,r) in combinations(C,2):
        d=x*q-y*p
        if d:
            a,o=(z*q-y*r)/d,(x*r-z*p)/d
            if all(f*a+g*o<=v for f,g,v in C):U.append((a,o))
    if not U:return 'inconsistent',None
    goals=[a*F(query)+o for a,o in U]
    return 'bounded',(min(goals),max(goals))

if __name__=='__main__':
    cards=json.loads(Path(__file__).with_name('cases.json').read_text())
    for key,c in cards.items():
        for q in c['queries']:
            print(key,q,window(paired(c),c['rate'],q))
