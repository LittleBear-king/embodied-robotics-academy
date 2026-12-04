"""Exact conditional least-squares baseline; intentionally synthetic, no devices."""
from dataclasses import dataclass,replace
from fractions import Fraction as F

@dataclass(frozen=True)
class Sample:
    group:str; split:str; obs:int; intent:int; action:int; visible:bool=True

def fit(rows,conditioned):
    split,total,count={},{},{}
    for r in rows:
        if r.split not in ('train','test'): raise ValueError('split')
        if split.setdefault(r.group,r.split)!=r.split: raise ValueError('source leakage')
        if not r.visible: raise ValueError('input unavailable')
        if r.split!='train': continue
        k=(r.obs,r.intent) if conditioned else (r.obs,)
        total[k]=total.get(k,0)+r.action
        count[k]=count.get(k,0)+1
    if not total: raise ValueError('no train')
    return {k:F(y,count[k]) for k,y in total.items()}

def score(model,rows,conditioned):
    labels=[]
    for r in rows:
        if r.split!='test': continue
        k=(r.obs,r.intent) if conditioned else (r.obs,)
        if k not in model: raise ValueError('unseen input')
        labels.append((model[k]-r.action)**2)
    if not labels: raise ValueError('no test')
    return sum(labels,F())/len(labels)

def main():
    a=Sample('boot0','train',0,-1,-2)
    rows=[a,replace(a,intent=1,action=2),replace(a,group='boot1',split='test',action=-3),
          replace(a,group='boot1',split='test',intent=1,action=3)]
    plain,cond=fit(rows,False),fit(rows,True)
    assert plain=={(0,):0} and cond=={(0,-1):-2,(0,1):2}
    assert score(plain,rows,False)==9 and score(cond,rows,True)==1
    assert fit([replace(r,action=1000) if r.split=='test' else r for r in rows],True)==cond
    for f,why in [(lambda:fit(rows+[replace(a,split='test')],True),'source leakage'),
                  (lambda:fit([replace(a,visible=False)],True),'input unavailable'),
                  (lambda:score(cond,[replace(rows[2],intent=0)],True),'unseen input')]:
        try: f()
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('unconditioned MSE=9; intent-conditioned MSE=1; unseen inputs rejected; three negative checks passed')
if __name__=='__main__': main()
