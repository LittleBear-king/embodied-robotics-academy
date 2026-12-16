from collections import Counter
from fractions import Fraction as Q
from itertools import product

# Two fixed four-card bins. None is an unknown verification result.
VERSIONS = (
    ((1,1,1,0),(1,0,0,0)),
    ((1,1,1,1),(1,0,0,0)),
    ((1,1,1,1),(1,1,1,0)),
)

def classify(bins):
    if len(bins)!=2 or any(len(x)!=4 for x in bins):
        raise ValueError('fixed bins')
    lo = [sum(v==1 for v in x) for x in bins]
    hi = [sum(v!=0 for v in x) for x in bins]
    if min(hi)<3:
        return 'fails'
    if min(lo)>=3 and all(None not in x for x in bins):
        return 'passes'
    return 'pending'

def enumerate_stop(bits, blocks):
    tags = Counter()
    for s in product((0,1),repeat=bits*blocks):
        first = next((i+1 for i in range(blocks)
                      if all(s[i*bits:(i+1)*bits])), None)
        tags[first] += 1
    return tags

def analytical_stop(bits,blocks):
    size=2**bits
    return Counter({**{i:(size-1)**(i-1)*size**(blocks-i)
                       for i in range(1,blocks+1)}, None:(size-1)**blocks})

def need(ok,label):
    if not ok:
        raise RuntimeError(label)

need(tuple(map(classify,VERSIONS))==('fails','fails','passes'),'predeclared per-bin gate')
need(classify(((1,1,1,1),(1,1,None,None)))=='pending','unknown is not zero')
need(classify(((1,1,1,1),(1,1,1,None)))=='pending','complete roster still required')
need((sum(map(sum,VERSIONS[1]))>=5) and classify(VERSIONS[1])=='fails','pooled rule trap')
tested=0
for b in range(1,5):
    for k in range(1,4):
        h=enumerate_stop(b,k)
        need(h==analytical_stop(b,k) and sum(h.values())==2**(b*k),'two-path stop times')
        tested+=1
h=enumerate_stop(4,3)
need((h[1],h[2],h[3],h[None])==(256,240,225,3375),'first-hit counts')
need(Q(h[1]+h[2]+h[3],sum(h.values()))==Q(721,4096),'all looks')
print('fixed-bin versions:', *map(classify,VERSIONS))
print('first-hit / no-hit:',h[1],h[2],h[3],h[None])
print('one look / three looks:',Q(1,16),Q(721,4096))
print('exact full-histogram cases:',tested)

def constructive_gate(bins):
    # Can each four-paper bin be completed without missing its count threshold?
    for bucket in bins:
        if not any(sum(x)>=3 for x in product(
                *((0,1) if z is None else (z,) for z in bucket))):
            return 'fails'
    if any(z is None for bucket in bins for z in bucket):
        return 'pending'
    return 'passes'

gate_cases = 0
for raw in product((0,1,None),repeat=8):
    bins = (raw[:4],raw[4:])
    need(classify(bins)==constructive_gate(bins),'gate vs feasible completion')
    gate_cases+=1
print('two-route fixed-gate cases:',gate_cases)

overlap = sum(all(s[:4]) or all(s[1:]) for s in product((0,1),repeat=5))
need(overlap==3 and Q(overlap,32) != Q(31,256),'overlapping-look counterexample')
print('overlap / disjoint two looks:',Q(overlap,32),Q(31,256))
