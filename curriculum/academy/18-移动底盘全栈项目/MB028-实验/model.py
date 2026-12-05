import json
from fractions import Fraction as Q
from pathlib import Path

def fixed_count(card):
    if card is None or any(v is None for v in card):
        return 'uncovered',None
    n,w,qualified=card
    if not qualified:
        return 'uncovered',None
    w=Q(w)
    if type(n) is not int or n<0 or w<=0:
        return 'invalid',None
    return 'eligible',(Q(max(0,n-1))/w,Q(n+1)/w)

def period(card):
    if card is None or any(v is None for v in card):
        return 'uncovered',None
    obs,error,age,ttl,qualified=card
    if not qualified:
        return 'uncovered',None
    p,e,a,t=map(Q,(obs,error,age,ttl))
    if e<0 or a<0 or t<0 or p<=e:
        return 'invalid',None
    if a>t:
        return 'stale',None
    return 'eligible',(1/(p+e),1/(p-e))

def choose(a,b,previous,h,comparable=True):
    f=fixed_count(a)
    p=period(b)
    h=Q(h)
    options={k:x[1] for k,x in (('fixed',f),('period',p)) if x[1] is not None}
    if h<0 or previous not in (None,'fixed','period'):
        return 'invalid_selection',f,p
    if not options:
        return 'no_estimator',f,p
    if not comparable:
        return 'incomparable_support',f,p
    if len(options)==1:
        return next(iter(options)),f,p
    lf,uf=options['fixed']
    lp,up=options['period']
    if max(lf,lp)>min(uf,up):
        return 'conflict',f,p
    widths={'fixed':uf-lf,'period':up-lp}
    if previous in options:
        other='fixed' if previous=='period' else 'period'
        winner=other if widths[previous]-widths[other]>h else previous
    else:
        winner=min(widths,key=widths.get)
    return winner,f,p

def render(x):
    if x is None:return None
    if isinstance(x,tuple):return [render(z) for z in x]
    return str(x)

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={k:render(choose(*args)) for k,args in data.items()}
    print(json.dumps({'cases':out,'real_capture':False,'real_speed_established':False},sort_keys=True))
if __name__=='__main__':
    main()
