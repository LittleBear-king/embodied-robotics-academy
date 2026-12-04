"""Synthetic Boolean structural models, not equipment instructions."""
from itertools import product

MODELS=('fork','forward','reverse')
BIT=(0,1)

def forward(model,u,fix_l,fix_s):
    if model=='fork':
        return (u if fix_l is None else fix_l, u if fix_s is None else fix_s)
    if model=='forward':
        l=u if fix_l is None else fix_l
        return l,l if fix_s is None else fix_s
    s=u if fix_s is None else fix_s
    return (s if fix_l is None else fix_l),s

def solve(model,u,fix_l,fix_s):
    out=[]
    for l,s in product(BIT,repeat=2):
        base_l = s if model=='reverse' else u
        base_s = l if model=='forward' else u
        if l==(base_l if fix_l is None else fix_l) and s==(base_s if fix_s is None else fix_s):
            out.append((l,s))
    if len(out)!=1:
        raise RuntimeError(out)
    return out[0]

def main():
    comparisons=0
    for model,u,l,s in product(MODELS,BIT,(None,*BIT),(None,*BIT)):
        if forward(model,u,l,s)!=solve(model,u,l,s):
            raise RuntimeError((model,u,l,s))
        comparisons+=1
    natural=((0,0),(1,1))
    for model in MODELS:
        if tuple(forward(model,u,None,None) for u in BIT)!=natural:
            raise RuntimeError(model)
    anchors={
        ('fork',0,1,None):(1,0),
        ('forward',0,1,None):(1,1),
        ('reverse',0,1,None):(1,0),
        ('fork',0,None,1):(0,1),
        ('forward',0,None,1):(0,1),
        ('reverse',0,None,1):(1,1),
        ('forward',1,0,None):(0,0),
        ('reverse',1,None,0):(0,0),
    }
    for args,want in anchors.items():
        if forward(*args)!=want or solve(*args)!=want:
            raise RuntimeError(args)
    print(f'anchors={len(anchors)} comparisons={comparisons} same_natural_signature=3 no_io=true')
if __name__=='__main__':
    main()
