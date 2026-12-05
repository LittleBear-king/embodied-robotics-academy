from fractions import Fraction as F
from pathlib import Path
import json

SCORES={'hit':1,'free':-1,'neutral':0}


def odds(p):
    p=F(p)
    if not 0<p<1:
        raise ValueError('prior or inverse probability outside (0,1)')
    return p/(1-p)


def inverse_ratio(q,baseline):
    return odds(q)/odds(baseline)


def apply_inverse(prior,q,baseline):
    o=odds(prior)*inverse_ratio(q,baseline)
    return o/(1+o)


def summarize(prior,events):
    initial=odds(prior)
    seen={}
    score=0
    states=[]
    for e in events:
        word=e.get('kind')
        key=e.get('id')
        if not key or e.get('qualified') is not True or word not in SCORES:
            states.append('unverified')
        elif key in seen:
            states.append('duplicate' if seen[key]==word else 'identity_conflict')
        else:
            seen[key]=word
            score+=SCORES[word]
            states.append('accepted')
    o=initial*F(3)**score
    positive=list(seen.values()).count('hit')
    negative=list(seen.values()).count('free')
    return {'prior':F(prior),'score':score,'probability':o/(1+o),'states':states,
            'accepted':len(seen),'positive':positive,'negative':negative,
            'neutral':len(seen)-positive-negative,'unobserved':not seen}


def clamped(stream):
    s=0
    for x in stream:
        s=max(-1,min(1,s+x))
    return s


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    print(json.dumps({'receipt':summarize('1/2',c['receipt']),
                      'wrong_repeat_probability':F(3**5,1+3**5),
                      'inverse_once':apply_inverse(c['baseline'],c['inverse_q'],c['baseline']),
                      'clamp_after_each':clamped([1,1,-1]),'unclamped':1},
                     default=str,sort_keys=True))
