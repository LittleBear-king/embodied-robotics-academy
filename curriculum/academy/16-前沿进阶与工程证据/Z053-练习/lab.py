from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json, sys

cases = {
    'A': (0, [0,1,2,3,3], [0]*4, [0]*4, 1, None),
    'B': (0, [0]*5, [0]*4, [0,1,0,0], 1, None),
    'C': (0, [0,2,0], [0]*2, [0]*2, 1, 1),
    'D': (0, [0]*4, [1,1,0], [0]*3, 1, None),
}

def run(case,f,b):
    x, r, ns, ds, K, L = case
    xs, es, rows = [x], [], []
    for k, (n,d) in enumerate(zip(ns,ds)):
        p = r[k+1]-r[k]
        y = x+n
        ff, fb = f*p, b*K*(r[k]-y)
        q = ff+fb
        u = q if L is None else max(-L,min(L,q))
        z = x+u+d
        en = r[k+1]-z
        rows.append([k,r[k],r[k+1],x,y,ff,fb,q,u,d,z,en,q-u])
        x = z
        xs.append(x)
        es.append(en)
    return {'x': xs, 'e': es, 'rows': rows, 'sse': sum(e*e for e in es),
            'cuts': sum(row[-1]!=0 for row in rows),'peak': max(map(abs,es)),
            'final': es[-1], 'iae': sum(map(abs,es))}

def paper():
    out = {}
    for key, case in cases.items():
        rs = {f'{f}{b}':run(case,f,b) for f,b in product((0,1),repeat=2)}
        a,c,d,e = (rs[q]['sse'] for q in ('00','10','01','11'))
        out[key] = {'runs':rs,'front':[a-c,d-e],'back':[a-d,c-e],
                    'interaction':a-c-d+e,'total':a-e}
    return out

def enum():
    count = 0
    for e,p,n,d,f,b,k,L in product(range(-2,3),range(-2,3),range(-1,2),
                                   range(-1,2),(0,1),(0,1),(0,F(1,2),1,2),(None,0,1,2)):
        rr = run((-e,[0,p],[n],[d],k,L),f,b)['rows'][0]
        en = (1-b*k)*e +(1-f)*p +b*k*n-d+rr[-1]
        if en!=rr[-2]:
            raise ValueError('coordinate identity')
        count += 1
    return count

def main():
    if len(sys.argv)!=2:
        raise SystemExit('usage: lab.py NEW_DIRECTORY')
    dst=Path(sys.argv[1])
    output={'schema':'Z053.paper.v1','cases':paper(),'grid':enum(),
            'columns':['k','r','r_next','x','y','ff','fb','q','u','d','x_next','e_next','cut_gap']}
    dst.mkdir()
    (dst/'report.json').write_text(json.dumps(output,sort_keys=True,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    main()
