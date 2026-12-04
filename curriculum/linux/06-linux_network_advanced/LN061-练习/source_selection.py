"""Synthetic labels only; no probes, tracing, devices, clocks or networking."""
from itertools import product

PLAN=tuple('abcd')
IN=frozenset('abc')
OUT=frozenset('ab')

def assess(planned, truth, chosen, delivered):
    truth=set(truth)
    chosen=set(chosen)
    visible=set(delivered)
    if len(visible)!=len(delivered) or not visible<=chosen<=truth<=set(planned):
        return 'INVALID'
    return (len(planned),len(truth),len(chosen),len(visible),
            tuple(sorted(truth-chosen)),tuple(sorted(chosen-visible)),
            2*len(truth)+3*len(chosen)+len(visible))

def observed_pair(ingress, chosen, lost):
    return tuple(sorted(ingress)), tuple(sorted(set(chosen)-set(lost)))

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    a=assess(PLAN,IN,IN,'ab')
    b=assess(PLAN,OUT,OUT,'ab')
    tests=[
       ('same visible',observed_pair(IN,IN,'c'),observed_pair(IN,OUT,())),
       ('observer gap',a,(4,3,3,2,(),('c',),17)),
       ('not completed',b,(4,2,2,2,(),(),12)),
       ('policy excluded',assess(PLAN,IN,'ab','ab'),(4,3,2,2,('c',),(),14)),
       ('bad custody',assess(PLAN,IN,'ab','ac'),'INVALID'),
       ('double delivery',assess(PLAN,IN,'ab','aab'),'INVALID'),
       ('known empty',assess(PLAN,(),(),()),(4,0,0,0,(),(),0)),
    ]
    for t in tests: check(*t)
    n=0
    for tiers in product(range(4),repeat=len(PLAN)):
        # Tier 0 outside, 1 policy-omitted, 2 selected/lost, 3 delivered.
        piles=[tuple(k for k,t in zip(PLAN,tiers) if t==i) for i in range(4)]
        p,o,l,d=piles
        truth=o+l+d; chosen=l+d
        expected=(4,len(o)+len(l)+len(d),len(l)+len(d),len(d),o,l,
                  2*len(o)+5*len(l)+6*len(d))
        check(tiers,assess(PLAN,truth,chosen,d),expected); n+=1
    print('LN061 synthetic event source selection')
    print(f'fixed={len(tests)} tier_grid={n}')
    print('same visible a,b: source3 selected3 delivered2 with observer loss c vs source2 selected2 delivered2')
    print('policy exclusion c is not delivery loss; paper work 17/12/14')

if __name__=='__main__': main()
