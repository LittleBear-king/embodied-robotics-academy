from fractions import Fraction as F
from pathlib import Path
import json

def scheduling(r,d,T,era,stamp):
    if not stamp or stamp['era']!=era:
        return ('unknown' if d<=T else 'pending',None,None)
    b,c=stamp['begin'],stamp['finish']
    b=F(b) if b is not None else None
    c=F(c) if c is not None else None
    if b is not None and not r<=b<=T:raise ValueError('begin bounds')
    if c is None:return ('unknown' if d<=T else 'pending',None,None)
    if not (r if b is None else b)<=c<=T:raise ValueError('finish bounds')
    return ('on_time' if c<=d else 'late',None if b is None else b-r,c-r)

def evidence(T,era,proof,g=F(1,2),eps=F(1,4)):
    if not proof or proof['era']!=era or proof['usable'] is not True:
        return ('unknown',None,None)
    a,x,b,y=map(F,proof['states'])
    if not a<b<=T:raise ValueError('state horizon')
    t=a
    predicted=x
    for begin,end,u in proof['holds']:
        begin,end,u=map(F,(begin,end,u))
        if begin!=t or end<=begin or end>b:return ('unknown',None,None)
        predicted+=g*u*(end-begin)
        t=end
    if t!=b:return ('unknown',None,None)
    rem=y-predicted
    return ('match' if abs(rem)<=eps else 'mismatch',predicted,rem)

def replay(book):
    T=F(book['asof'])
    era=book['era']
    P=book['plan']
    known=set()
    captures={}
    for k,c in book['capture']:
        if k in captures:raise ValueError('duplicate capture')
        captures[k]=c
    out=[]
    for k,r,d in P:
        if k in known:raise ValueError('duplicate plan')
        known.add(k)
        r,d=map(F,(r,d))
        if r>d:raise ValueError('bad deadline')
        c=captures.get(k,{})
        s=scheduling(r,d,T,era,c.get('schedule'))
        m=evidence(T,era,c.get('model'))
        out.append((k,s,m))
    if set(captures)-known:raise ValueError('unknown capture')
    return out

if __name__=='__main__':
    c=json.loads(Path(__file__).with_name('cases.json').read_text())
    for row in replay(c): print(row)
