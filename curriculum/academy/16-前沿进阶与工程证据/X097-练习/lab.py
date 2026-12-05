from argparse import ArgumentParser
from fractions import Fraction as Q
from itertools import product
from json import dumps
from pathlib import Path

S=((0,0),)
def fail(cost):
    return ((1,cost),)
def pending(cost):
    return ((0,0),(1,cost))

CASES=(
 ('A','v1',(fail(1),fail(1))+ (S,)*6),
 ('B','v1',(fail(8),)+(S,)*7),
 ('C','v1',(fail(2),pending(9),pending(1))+(S,)*5),
 ('D','v1',(S,)*8),
 ('E','v1',(((0,3),),)+(S,)*7),
 ('F','v2',(fail(1),)+(S,)*7),
)

def summarize(name,scope,rows):
    r={'id':name,'status':None,'pairs':None,'failure':None,'cost':None,
       'conditional_failure_cost':None,'exceeds_four':None}
    if scope!='v1':
        r['status']='incomparable'
        return r
    if len(rows)!=8 or any(not opts or any(type(e) is not int or type(c) is not int or e not in (0,1) or c<0 or (not e and c) for e,c in opts) for opts in rows):
        r['status']='invalid'
        return r
    totals=set(); conditional=set(); exceed=set(); undefined=False
    for sample in product(*rows):
        n=sum(e for e,c in sample); cost=sum(c for e,c in sample)
        totals.add((n,cost))
        if n: conditional.add(Q(cost,n))
        else: undefined=True
        exceed.add(sum(c>4 for e,c in sample))
    pairs=sorted(totals)
    r['pairs']=[[str(Q(n,8)),str(Q(c,8))] for n,c in pairs]
    r['failure']=[str(Q(min(n for n,c in pairs),8)),str(Q(max(n for n,c in pairs),8))]
    r['cost']=[str(Q(min(c for n,c in pairs),8)),str(Q(max(c for n,c in pairs),8))]
    r['conditional_failure_cost']={'defined_worlds_can_have':sorted(map(str,conditional)), 'undefined_possible':undefined}
    r['exceeds_four']=[str(Q(min(exceed),8)),str(Q(max(exceed),8))]
    r['status']='descriptive'
    return r

def make_svg(rows):
    x0,y0,stepx,stepy=76,258,112,112
    colors={'A':'#2257a6','B':'#9a3a20','C':'#296645','D':'#363944'}
    offsets={'A':(8,17),'B':(8,-9),'C':(8,-8),'D':(5,-8)}
    marks=[f'<svg xmlns="http://www.w3.org/2000/svg" width="560" height="320" viewBox="0 0 560 320">',
           '<title>Synthetic failure frequency and cost</title>',
           '<desc>Eight toy slots per policy. D, A, B and four attainable C points.</desc>',
           '<rect width="560" height="320" fill="white"/>',
           '<g fill="none" stroke="#4c5360"><path d="M76 34v224h450"/></g>',
           '<g font-family="sans-serif" font-size="12" fill="#202833">',
           '<text x="80" y="20">Cost per planned slot (toy units)</text>',
           '<text x="225" y="306">Failure fraction of eight planned slots</text>']
    for i in range(4):
        x=x0+i*stepx
        label='0' if not i else str(Q(i,8))
        marks.append(f'<text x="{x-6}" y="281">{label}</text>')
    for i in range(5):
        y=y0-i*stepy//2
        marks.append(f'<text x="40" y="{y+4}">{Q(i,2)}</text>')
    for r in rows:
        key=r['id']
        if key not in colors: continue
        dx,dy=offsets[key]
        for xval,yval in r['pairs']:
            x=x0+int(Q(xval)*8*stepx); y=y0-int(Q(yval)*stepy)
            marks.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{colors[key]}"/>')
            marks.append(f'<text x="{x+dx}" y="{y+dy}" fill="{colors[key]}">{key}</text>')
    return '\n'.join(marks+['</g>','</svg>'])+'\n'

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    rows=[summarize(*t) for t in CASES]
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps({'cases':rows},sort_keys=True,indent=2)+'\n',encoding='utf-8')
    (a.new_dir/'risk.svg').write_text(make_svg(rows),encoding='utf-8')
