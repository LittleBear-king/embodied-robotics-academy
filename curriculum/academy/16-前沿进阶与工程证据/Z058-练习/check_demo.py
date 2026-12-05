from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys
cards={
 'step':([0,1,1,1,1,1,1],['0','1','1/2','1/4','1/8','1/16','1/32']),
 'ramp':(list(range(7)),['0','1','3/2','7/4','15/8','31/16','63/32']),
 'square':([k*k for k in range(7)],['0','1','7/2','27/4','83/8','227/16','579/32']),
 'pulse':([0,1,1,0,0,0,0],['0','1','1/2','-3/4','-3/8','-3/16','-3/32']),
 'triangle':([0,1,2,1,0,0,0],['0','1','3/2','-1/4','-9/8','-9/16','-9/32']),
 'same_end_smooth':([0,1,2,3,4],['0','1','3/2','7/4','15/8']),
 'same_end_late':([0,0,2,4,4],['0','0','2','3','3/2']),
 'wave_start':([0,1,0,-1,0,1,0,-1,0],None),
}
waves={'wave4':([0,1,0,-1],['2/5','6/5','-2/5','-6/5','2/5']),
       'wave2':([1,-1],['4/3','-4/3','4/3'])}
def ck(ok,lab):
    if not ok: raise SystemExit('reject: '+lab)
def historical(r,e0,k):
    a=1-k
    dif=[v-u for u,v in zip(r,r[1:])]
    return [a**n*e0+sum(a**(n-1-j)*dif[j] for j in range(n)) for n in range(len(r))]
def oracle(r,es,k):
    return [[i,str(y),str(y-e),str(e),str(k*e) if i<len(r)-1 else None]
            for i,(y,e) in enumerate(zip(r,es))]
def stats(es):
    return [str(es[-1]),str(max(abs(e) for e in es)),str(sum(es)),str(sum(abs(e) for e in es))]
def validate(obj):
    ck(set(obj)=={'schema','columns','cases','stable','summary','metrics','grid'} and obj['schema']=='Z058.paper.v1','schema')
    ck(obj['columns']==['k','reference','position','error','increment_to_next'],'columns')
    ck(set(obj['cases'])==set(cards) and set(obj['stable'])==set(waves) and set(obj['metrics'])==set(cards),'card sets')
    k=F(1,2)
    for key,(r,fixed) in cards.items():
        es=historical(r,F(0),k)
        if fixed is not None: ck(list(map(str,es))==fixed,key+' hand')
        ck(obj['cases'][key]==oracle(r,es,k) and obj['metrics'][key]==stats(es),key+' finite history')
    for key,(r,fixed) in waves.items():
        a=1-k; n=len(r)
        dif=[r[(j+1)%n]-r[j] for j in range(n)]
        es=[sum(a**j*dif[(i-1-j)%n] for j in range(n))/(1-a**n) for i in range(n+1)]
        ck(list(map(str,es))==fixed and es[0]==es[-1],key+' periodic hand')
        ck(obj['stable'][key]==oracle(r+r[:1],es,k),key+' periodic convolution')
    ck(obj['summary']=={'wave4_sample_peak':'2/5','wave4_amp2':'1/5','wave4_signed_mean':'0',
                          'wave4_abs_mean':'4/5','wave4_mse':'4/5',
                          'triangle_reference_fall':2,'triangle_applied_fall':3},'summary')
    n=0
    for r,x,k in product(product(range(-2,3),repeat=4),(-2,0,1),(F(1,4),F(1,2),F(1),F(3,2))):
        e=historical(r,F(r[0]-x),k)
        neg=historical([-v for v in r],F(x-r[0]),k)
        shift=historical([v+7 for v in r],F(r[0]-x),k)
        D=max(abs(v-u) for u,v in zip(r,r[1:]))
        a=abs(1-k)
        for i,j in enumerate(e):
            ck(abs(j)<=a**i*abs(e[0])+D*(1-a**i)/(1-a),'independent envelope')
        ck(neg==[-v for v in e] and shift==e,'symmetry')
        n+=1
    ck(obj['grid']==n==7500,'grid size')
    print(f'OK: 8 finite histories + 2 periodic orbits, {n} envelopes and mirrored/translated cases')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
