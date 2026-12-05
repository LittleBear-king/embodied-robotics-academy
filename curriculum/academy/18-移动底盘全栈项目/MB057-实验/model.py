from fractions import Fraction as F
from pathlib import Path
import json


def correct(state,event):
    m,p=state
    r=F(event['R'])
    k=p/(p+r)
    return (m+k*(F(event['z'])-m),p*r/(p+r))


class Cache:
    def __init__(self,initial,lag):
        if initial[1]<=0 or lag<0:
            raise ValueError('out of classroom scope')
        self.anchor=tuple(map(F,initial))
        self.start=self.now=0
        self.lag=lag
        self.steps={}
        self.events={}
        self.seen={}
        self.era='A'

    def walk(self,end):
        state=self.anchor
        for t in range(self.start,end+1):
            prior=state
            for event in sorted(self.events.get(t,()), key=lambda e:e['id']):
                state=correct(state,event)
            if t!=end:
                u,q=self.steps[t]
                state=state[0]+u,state[1]+q
        return prior,state

    def current(self):
        return self.walk(self.now)[1]

    def advance(self,u,q):
        if q<0:
            raise ValueError('negative noise')
        self.steps[self.now]=(F(u),F(q))
        self.now+=1
        target=max(0,self.now-self.lag)
        if target>self.start:
            self.anchor=self.walk(target)[0]
            for t in range(self.start,target):
                self.steps.pop(t)
                self.events.pop(t,None)
            self.start=target

    def observe(self,event):
        if event.get('era')!=self.era:
            return 'wrong_era'
        stamp=event.get('t')
        if type(stamp) is not int:
            return 'unknown_time'
        identity=event['id']
        signature=(stamp,event['z'],event['R'])
        if identity in self.seen:
            return 'duplicate' if signature==self.seen[identity] else 'identity_conflict'
        if stamp<self.start:
            return 'too_old'
        if stamp>self.now:
            return 'future'
        if event['R']<=0:
            return 'invalid_noise'
        self.seen[identity]=signature
        self.events.setdefault(stamp,[]).append(dict(event))
        return 'accepted'


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    cache=Cache(c['initial'],2)
    for u,q in c['steps']:
        cache.advance(u,q)
    before=cache.current()
    naive=correct(before,c['late'])
    cache.observe(c['late'])
    print(json.dumps({'before':before,'replayed':cache.current(),'wrong_arrival_update':naive},
                     sort_keys=True,default=str))
