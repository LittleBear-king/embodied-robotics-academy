"""Two hidden modes and a binary noisy cue, entirely synthetic."""
from fractions import Fraction as Q

def update(prior,cue,reliability):
    if not 0<=prior<=1 or not 0<=reliability<=1: raise ValueError('probability')
    if cue is None: return prior
    if cue not in (-1,1): raise ValueError('cue')
    rp=reliability if cue==1 else 1-reliability
    rn=1-rp
    z=prior*rp+(1-prior)*rn
    if not z: raise ValueError('impossible observation')
    return prior*rp/z

def choose(p):
    if p>=Q(3,4): return 1
    if p<=Q(1,4): return -1
    return 0

def replay(rows):
    ids,groups,out=set(),{},[]
    for ident,group,split,cues in rows:
        if ident in ids: raise ValueError('duplicate')
        ids.add(ident)
        if groups.setdefault(group,split)!=split: raise ValueError('leak')
        p=Q(1,2)
        for cue in cues: p=update(p,cue,Q(3,4))
        out.append((p,choose(p)))
    return out

def main():
    rows=[('a','g0','train',[1,1]),('b','g0','train',[1,-1]),
          ('c','g1','test',[-1,-1]),('d','g1','test',[-1,None])]
    assert replay(rows)==[(Q(9,10),1),(Q(1,2),0),(Q(1,10),-1),(Q(1,4),-1)]
    assert replay([('e','g2','test',[None])])==[(Q(1,2),0)]
    for f,expected in [(lambda:update(Q(0),1,Q(1)),'impossible observation'),
                       (lambda:update(Q(1,2),2,Q(3,4)),'cue'),
                       (lambda:replay(rows+[('e','g0','test',[1])]),'leak')]:
        try: f()
        except ValueError as e: assert str(e)==expected
        else: raise AssertionError(expected)
    print('posteriors 9/10, 1/2, 1/10, 1/4; repeated/latest-cue contrast and 3 rejects passed')
if __name__=='__main__': main()
