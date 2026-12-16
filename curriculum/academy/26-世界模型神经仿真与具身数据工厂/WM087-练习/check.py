from fractions import Fraction as Q
from itertools import product
from math import comb

# Correct-answer indicator indexed by the same twelve frozen paper cards.
DATA = {
    4: ('111111000000', '111100110000'),
    8: ('111111110000', '111110001100'),
    12: ('111111111000', '111111000110'),
}

def paired(a, b):
    if len(a) != len(b) or not a or set(a+b) - {'0', '1'}:
        raise ValueError('expected nonempty matched binary vectors')
    tab = {key: 0 for key in product('01', repeat=2)}
    for key in zip(a,b):
        tab[key] += 1
    wins, losses = tab['1','0'], tab['0','1']
    return tab, Q(wins-losses, len(a)), exact(wins, losses)

def exact(wins, losses):
    n = wins + losses
    t = abs(wins - losses)
    return Q(sum(comb(n,j) for j in range(n+1) if abs(2*j-n) >= t), 2**n)

def enumerate_tail(wins, losses):
    n = wins + losses
    return Q(sum(abs(sum(s)) >= abs(wins-losses)
                 for s in product((-1,1), repeat=n)), 2**n)

def check(condition, label):
    if not condition:
        raise RuntimeError(label)

checks = 0
for n in range(13):
    for w in range(n+1):
        check(exact(w,n-w) == enumerate_tail(w,n-w), 'sign enumeration')
        checks += 1
for budget, (a,b) in DATA.items():
    tab, gap, p = paired(a,b)
    marginal_gap = Q(a.count('1')-b.count('1'),12)
    check(sum(tab.values()) == 12 and gap == marginal_gap, 'fixed cohort')
    check(paired(b,a)[1:] == (-gap, p), 'swap methods')
    check(paired(a[::-1],b[::-1]) == (tab,gap,p), 'joint reorder')
    print(budget, [tab[tuple(k)] for k in ('11','10','01','00')], gap, p)
a,b = DATA[8]
# Same marginal accuracy, but deliberately destroy the original pairing.
fake_b = '111111100000'
check(fake_b.count('1') == b.count('1'), 'marginals preserved')
check(paired(a,fake_b)[0] != paired(a,b)[0], 'pairing negative control')
check(paired(a,fake_b)[1:] == paired(a,b)[1:], 'tail may mask pairing error')
check(exact(5,0) == Q(1,16) and exact(6,0) == Q(1,32), 'discrete tail')
check(exact(4,0) == Q(1,8) and exact(8,4) == Q(397,1024), "same margin counterexample")
check(paired('111111000000','000000000000')[2] == Q(1,32), 'six discordant')
try:
    paired(a, b[:-1])
except ValueError:
    pass
else:
    raise RuntimeError('missing pair accepted')
print('exact independent tail comparisons:', checks)
