from fractions import Fraction as F
from itertools import product


KEY = ('paper-A', 'rule-1', 3)
BASE = (
    ('relation', 'adjustment', 'verification'),
    (('obs', 'gauge', 'ref', 'anchor'), 2),
    ((2,1),(8,5),(5,4)),
    ((0,0),(2,-4)),
    2,
    ((0,2),(2,4),(4,6),(6,8)),
    ((10,10,10,10),(7,7,7,7)),
    ((6,8,10,11),(0,0,0,0,4),1),
    (True,(KEY,(2,1)),(KEY,(2,1)),(-3,9)),
)
BAD = (
    ('relation', 'adjustment', 'adjustment'),
    (('obs','gauge','anchor'),2),
    ((2,1),(8,5),(5,5)),
    ((0,0),(2,-5)),
    1,
    ((0,2),(2,),(4,6),(6,8)),
    ((10,10,10,10),(7,8,9,10)),
    ((6,8,10,11),(0,0,0,0,4),0),
    (True,(KEY,(2,1)),(('paper-A','rule-1',2),(1,3)),(-3,9)),
)


def gate(i, data):
    if data is None:
        return 'MISSING'
    if i == 0:
        ok = data == ('relation','adjustment','verification')
    elif i == 1:
        chain,t = data
        ok = chain == ('obs','gauge','ref','anchor') and 2 <= t < 5
    elif i == 2:
        (x0,y0),(x1,y1),(x2,y2) = data
        ok = x0 < x2 < x1 and abs(F(y2-y0) - F(y1-y0,x1-x0)*(x2-x0)) <= 1
    elif i == 3:
        up,down = data
        ok = len(up) == len(down) == 2 and all(abs(b-a)<=4 for a,b in zip(up,down))
    elif i == 4:
        ok = 0 <= data-2 and data+1 <= 5
    elif i == 5:
        ok = len(data) == 4 and all(len(pair)==2 and (pair[1]-pair[0])**2==4
                                    for pair in data)
    elif i == 6:
        reference,witness = data
        diff = [a-b for a,b in zip(reference,witness)]
        p = [b-a for a,b in zip(diff,diff[1:])]
        ok = (len(reference)==len(witness)==4 and max(witness)-min(witness)<=1
              and not (abs(diff[-1]-diff[0])>=3 and
                       (all(n>0 for n in p) or all(n<0 for n in p))))
    elif i == 7:
        ticks,bins,flags = data
        raw = [round(F(x,4)) for x in ticks]
        clipped = [min(2,max(-2,q)) for q in raw]
        ok = tuple(clipped.count(k) for k in range(-2,3))==bins and sum(abs(q)>2 for q in raw)==flags
    else:
        ack, stored, active, outputs = data
        ok = ack and stored==active==(KEY,(2,1)) and outputs==(-3,9)
    return 'PASS' if ok else 'HOLD'


def assess(package):
    if len(package)!=9:
        raise ValueError('fixed package length')
    statuses = tuple(gate(i,data) for i,data in enumerate(package))
    return statuses, all(s=='PASS' for s in statuses), False


def check(a,b):
    if a!=b:
        raise RuntimeError((a,b))


def main():
    check(assess(BASE), (('PASS',)*9,True,False))
    check(gate(1,(BASE[1][0],5)), 'HOLD')
    check(gate(2,((2,1),(8,5),(5,3))), 'PASS')
    check(gate(4,4), 'PASS')
    check(gate(4,5), 'HOLD')
    check(gate(6,((4,5,6,7),(1,2,3,4))), 'HOLD')
    check(gate(7,((6,8,9,10),(0,0,0,0,4),0)), 'PASS')
    check(gate(8,(True,(KEY,(2,1)),(KEY,(2,1)),(-3,7))), 'HOLD')
    count = 0
    alphabet = ('PASS','HOLD','MISSING')
    for state in product(range(3),repeat=9):
        packet = tuple((BASE[i],BAD[i],None)[code] for i,code in enumerate(state))
        expected = tuple(alphabet[code] for code in state)
        check(assess(packet),(expected, sum(state)==0,False))
        count += 1
    print(f'PASS fixed=8 independent={count} synthetic_only no_release')


if __name__=='__main__':
    main()
