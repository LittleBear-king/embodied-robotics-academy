from fractions import Fraction as Q
from itertools import permutations, product

# paper id, ink domain, A outcome, B outcome, immutable A emblem, immutable B emblem.
PAPERS = (
    ('a','light',1,0,0,0), ('b','light',1,0,0,0),
    ('c','light',1,1,1,1), ('d','light',0,0,1,1),
    ('e','dark',1,0,0,0), ('f','dark',1,1,0,0),
    ('g','dark',0,0,1,1), ('h','dark',1,1,1,1),
)
GROUPS = ('light', 'dark')
WEIGHTS = (Q(1,4), Q(3,4))

def route_rows(rows):
    totals = [0,0]
    diffs = [0,0]
    mismatches = [0,0]
    for _,g,a,b,c,d in rows:
        k = GROUPS.index(g)
        totals[k] += 1
        diffs[k] += a-b
        mismatches[k] += c!=d
    if not all(totals):
        raise ValueError('target stratum absent')
    return (tuple(Q(x,n) for x,n in zip(diffs,totals)),
            tuple(mismatches))

def route_tables(rows):
    deltas, err = [], []
    for g in GROUPS:
        cells = {(a,b):sum(1 for r in rows if (r[1],r[2],r[3]) == (g,a,b))
                 for a,b in product((0,1), repeat=2)}
        control_agreements = sum(1 for r in rows if r[1] == g and r[4] == r[5])
        n = sum(cells.values())
        if not n:
            raise ValueError('target stratum absent')
        deltas.append(Q(cells[1,0]-cells[0,1],n))
        err.append(n-control_agreements)
    return tuple(deltas), tuple(err)

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

base = route_rows(PAPERS)
need(base == route_tables(PAPERS) == ((Q(1,2),Q(1,4)), (0,0)), 'fixture')
need(route_rows(PAPERS[::-1]) == base, 'joint order')
weighted = sum(w*d for w,d in zip(WEIGHTS,base[0]))
need(weighted == Q(5,16) and sum(base[0])/2 == Q(3,8), 'estimands')
# Misassociate B cards within the light domain; preserve B margins and all A data.
wrong = list(PAPERS)
for i,j in ((0,2),(2,0)):
    wrong[i] = PAPERS[i][:3] + (PAPERS[j][3], PAPERS[i][4], PAPERS[j][5])
drift = route_rows(wrong)
need(drift == route_tables(wrong) == (base[0],(2,0)), 'margin masking')
# Swap two B cards with the same emblem and different outcome. Count stays zero.
silent = list(PAPERS)
for i,j in ((2,3),(3,2)):
    silent[i] = PAPERS[i][:3] + (PAPERS[j][3], PAPERS[i][4], PAPERS[j][5])
need(silent != list(PAPERS) and route_rows(silent) == route_tables(silent) == base,
     'control cannot certify identity')
for method in (route_rows,route_tables):
    try:
        method(PAPERS[:4])
    except ValueError:
        pass
    else:
        raise RuntimeError('missing target group was ignored')
silent_permutations = 0
permutation_counts = [0] * 5
for perm in permutations(range(4)):
    arranged = tuple(r[:3] + (PAPERS[j][3], r[4], PAPERS[j][5])
                     for r,j in zip(PAPERS[:4],perm)) + PAPERS[4:]
    left, right = route_rows(arranged), route_tables(arranged)
    need(left == right and left[0] == base[0], "permutation comparison")
    silent_permutations += left[1] == (0,0)
    permutation_counts[left[1][0]] += 1
need(silent_permutations == 4, "silent permutation count")
need(permutation_counts == [4,0,16,0,4], "permutation mismatch histogram")
cases = 0
states = tuple(product((0,1), repeat=4))
for a,b,c in product(states, repeat=3):
    rows = (('a','light',*a), ('b','light',*b), ('c','dark',*c))
    need(route_rows(rows) == route_tables(rows),'exhaustive')
    cases += 1
print('domain differences / emblem mismatches:', *base)
print('weighted / pooled:', weighted, sum(base[0])/2)
print('broken / silent mismatches:', drift[1], route_rows(silent)[1])
print('two-path exact cases:', cases)
print("shallow permutation mismatches:", permutation_counts)
