from collections import Counter
from fractions import Fraction as Q
from itertools import combinations, product

# Paper-card delay in days under the actually displayed (fictional) allocation.
DAYS = (1,2,5,6,1,3,4,8)
BLOCKS = ((0,1,2,3),(4,5,6,7))
OBS = frozenset((0,1,4,5))

def allocation_distribution(days, blocks):
    # Global list of equal-sized groups; filter by the declared block quotas.
    n = len(days)
    result = Counter()
    for pick in combinations(range(n), n//2):
        take = set(pick)
        if any(sum(i in take for i in block) != len(block)//2 for block in blocks):
            continue
        score = sum(-v if i not in take else v for i,v in enumerate(days))
        result[score] += 1
    return result

def block_distribution(days, blocks):
    # Separately count each local group total, then convolve their histograms.
    totals = Counter({0:1})
    for block in blocks:
        vals = tuple(days[i] for i in block)
        local = Counter(map(sum, combinations(vals,len(vals)//2)))
        second = Counter()
        for x,n in totals.items():
            for y,m in local.items():
                second[x+y] += n*m
        totals = second
    return Counter({2*x-sum(days):n for x,n in totals.items()})

def p_two(hist, observed):
    return Q(sum(n for score,n in hist.items() if abs(score)>=abs(observed)),
             sum(hist.values()))

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

s = sum(2*DAYS[i] for i in OBS)-sum(DAYS)
need(Q(s,4) == -4, 'observed difference')
a,b = allocation_distribution(DAYS,BLOCKS), block_distribution(DAYS,BLOCKS)
need(a == b and sum(a.values()) == 36 and p_two(a,s) == Q(1,18),'restricted')
wrong = allocation_distribution(DAYS,(tuple(range(8)),))
need(sum(wrong.values()) == 70 and p_two(wrong,s) == Q(1,35),'wrong design negative')
need(sum(a.values()) != len(a),'score multiplicities matter')
need(len(a) == 15 and a[-6] == 4 and a[0] == 4, "explicit repeated score buckets")
need(a[-16] == a[16] == 1 and p_two(a,-16) == Q(1,18), "observed and complement")
need(all(a[k] == a[-k] for k in a), "complement symmetry")
flat = allocation_distribution((2,)*8,BLOCKS)
need(flat == Counter({0:36}) and p_two(flat,0) == 1, "ties including observed")
count = 0
for days in product(range(3),repeat=8):
    a,b = allocation_distribution(days,BLOCKS), block_distribution(days,BLOCKS)
    need(a==b and sum(a.values())==36,'exhaustive multiset cross-check')
    count+=1
print('observed days difference:',Q(s,4))
print('restricted / wrong designs:', '36',Q(1,18),'70',Q(1,35))
print('finite cross-checks:',count)
