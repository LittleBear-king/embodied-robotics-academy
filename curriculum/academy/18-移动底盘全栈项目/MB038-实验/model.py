from fractions import Fraction as F
from collections import defaultdict
from pathlib import Path
import json

def normalize(rows):
    out={}
    sources=set()
    for key,source,floor,load,l,r,s,w in rows:
        if key in out or source in sources: raise ValueError('duplicate lineage')
        sources.add(source)
        out[key]=(source,(floor,load),*map(F,(l,r,s,w)))
    return out

def train(rows, keys, B):
    B=F(B)
    if B<=0 or not keys: raise ValueError('positive track and nonempty train')
    aa=bb=ay=by=F(0)
    for k in keys:
        _,_,l,r,s,w=rows[k]
        dl,dr=s-B*w/2,s+B*w/2
        aa+=l*l
        bb+=r*r
        ay+=l*dl
        by+=r*dr
    if not aa or not bb: return None
    return (ay/aa,by/bb)

def evaluate(rows, t, h, mode, B=2, caps=(F(1,4),F(1,4))):
    if mode not in ('within','floor','load','cell') or set(t)&set(h) or not h:
        raise ValueError('split')
    if len(set(t))!=len(t) or len(set(h))!=len(h): raise ValueError('duplicate key')
    B=F(B)
    which={'floor':lambda c:c[0], 'load':lambda c:c[1], 'cell':lambda c:c}
    if mode in which:
        f=which[mode]
        if {f(rows[k][1]) for k in t}&{f(rows[k][1]) for k in h}:
            return ('leakage',None,())
    pars=train(rows,t,B)
    if pars is None: return ('unidentifiable',None,())
    if min(pars)<=0 or any(F(c)<=0 for c in caps): raise ValueError('parameter domain')
    groups=defaultdict(list)
    for k in h:
        _,g,l,r,s,w=rows[k]
        dl,dr=l*pars[0],r*pars[1]
        groups[g].append((abs(s-(dl+dr)/2),abs(w-(dr-dl)/B)))
    report=[]
    for g,z in sorted(groups.items()):
        ds,dw=(max(a[i] for a in z) for i in (0,1))
        report.append((g,len(z),ds,dw,'pass' if ds<=caps[0] and dw<=caps[1] else 'fail'))
    return ('tested',pars,tuple(report))

def contrast_cells(rows):
    cells={v[1] for v in rows.values()}
    floors={a for a,b in cells}
    loads={b for a,b in cells}
    return (bool(len(floors)>1 and any(sum(y==b for x,y in cells)>1 for b in loads)),
            bool(len(loads)>1 and any(sum(x==a for x,y in cells)>1 for a in floors)))

if __name__=='__main__':
    book=json.loads(Path(__file__).with_name('cases.json').read_text())
    rows=normalize(book['rows'])
    for name,t,h,mode in book['splits']:
        print(name,evaluate(rows,t,h,mode))
