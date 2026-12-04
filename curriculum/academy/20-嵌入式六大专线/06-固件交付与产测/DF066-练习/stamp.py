from collections import namedtuple
from itertools import product

Stamp = namedtuple('Stamp','station generation clock event mono wall')
A = Stamp('S1',3,'M','start',2,100)
LIMIT = 4


def judge(start, end):
    if start is None or end is None:
        return 'MISSING',None
    if start[:3] != end[:3]:
        return 'INCOMPARABLE',None
    if (start.event,end.event) != ('start','done'):
        return 'WRONG_EDGE',None
    if start.mono is None or end.mono is None:
        return 'MISSING',None
    if end.mono < start.mono:
        return 'REVERSE',None
    delta = end.mono-start.mono
    return ('IN_TIME' if delta<=LIMIT else 'LATE'),delta


def verify(actual,expected):
    if actual != expected:
        raise RuntimeError((actual,expected))


def main():
    done = A._replace(event='done',mono=6,wall=97)
    verify(judge(A,done),('IN_TIME',4))
    verify(judge(A,done._replace(mono=7,wall=100)),('LATE',5))
    verify(judge(A,done._replace(mono=2,wall=200)),('IN_TIME',0))
    verify(judge(A,done._replace(mono=1,wall=200)),('REVERSE',None))
    verify(judge(A,done._replace(generation=4)),('INCOMPARABLE',None))
    verify(judge(A,done._replace(clock='N')),('INCOMPARABLE',None))
    verify(judge(A,done._replace(station='S2')),('INCOMPARABLE',None))
    verify(judge(A,done._replace(event='seen')),('WRONG_EDGE',None))
    verify(judge(A,done._replace(mono=None)),('MISSING',None))
    verify(judge(A,done._replace(wall=None)),('IN_TIME',4))
    total = 0
    for t0,t1,w0,w1,same in product(range(8),range(8),(97,100,103),
                                    (97,100,103),(False,True)):
        start = A._replace(mono=t0,wall=w0)
        end = done._replace(mono=t1,wall=w1,generation=3 if same else 4)
        timely = set(range(t0,t0+5))
        route = 'INCOMPARABLE' if not same else (
            'IN_TIME' if t1 in timely else 'LATE' if t1>=t0+5 else 'REVERSE')
        distance = len(range(t0,t1)) if route in ('IN_TIME','LATE') else None
        verify(judge(start,end),(route,distance))
        total += 1
    print(f'PASS fixed=10 independent={total} synthetic_only no_clock_access')


if __name__=='__main__':
    main()
