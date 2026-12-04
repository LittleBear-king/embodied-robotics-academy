"""Asynchronous elementary backups on a fixed synthetic chain."""
from fractions import Fraction as Q
G={'a':(0,'b'),'b':(0,'c'),'c':(8,'t'),'t':None}
GAMMA=Q(1,2)
ZERO=dict.fromkeys(G,Q())

def backup(values,s):
    if s not in G or set(values)!=set(G): raise ValueError('state')
    if values['t']!=0: raise ValueError('terminal')
    edge=G[s]
    return edge[0]+GAMMA*values[edge[1]] if edge else Q()

def stream(start,events):
    versions=[dict(start)]
    for s,read in events:
        if not 0<=read<len(versions): raise ValueError('snapshot')
        v=dict(versions[-1])
        v[s]=backup(versions[read],s)
        versions.append(v)
    return versions
def synchronous(values):
    return {s:backup(values,s) for s in G}

def main():
    reverse=stream(ZERO,[('c',0),('b',1),('a',2)])[-1]
    forward=stream(ZERO,[('a',0),('b',1),('c',2)])[-1]
    stale=stream(ZERO,[('c',0),('b',0),('a',0)])[-1]
    assert reverse=={'a':2,'b':4,'c':8,'t':0}
    assert forward==stale==synchronous(ZERO)=={'a':0,'b':0,'c':8,'t':0}
    assert synchronous(synchronous(synchronous(ZERO)))==reverse
    assert stream(ZERO,[(s,j) for j,s in enumerate('ab'*5)])[-1]==ZERO
    assert stream(ZERO,[(s,j) for j,s in enumerate('abc'*3)])[-1]==reverse
    for f,why in [(lambda:stream(ZERO,[('a',1)]),'snapshot'),
                  (lambda:stream(ZERO,[('bad',0)]),'state'),
                  (lambda:backup({**ZERO,'t':1},'c'),'terminal')]:
        try:f()
        except ValueError as e: assert str(e)==why
        else:raise AssertionError(why)
    print('reverse reaches (2,4,8) in three writes; stale and forward=(0,0,8); starvation fails; 3 rejects passed')
if __name__=='__main__':main()
