"""用固定词元序号对照推理时间线与接收时间线。整数毫秒。"""
from math import ceil
import json


def stats(ts):
    gaps = [b-a for a,b in zip(ts,ts[1:])]
    if not gaps:
        return dict(gaps=[],mean=None,p95=None,max=None)
    return dict(gaps=gaps,mean=sum(gaps)/len(gaps),
                p95=sorted(gaps)[ceil(.95*len(gaps))-1],max=max(gaps))


def compare(token_times, chunks):
    token_times = list(token_times)
    chunks = [(t,list(ids)) for t,ids in chunks]
    if any(not isinstance(t,int) or t<0 for t in token_times):
        raise ValueError('invalid token time')
    if any(a>b for a,b in zip(token_times,token_times[1:])):
        raise ValueError('token timeline reverses')
    if any(not isinstance(t,int) or t<0 or not ids for t,ids in chunks):
        raise ValueError('invalid chunk')
    if any(a[0]>b[0] for a,b in zip(chunks,chunks[1:])):
        raise ValueError('chunk timeline reverses')
    expected = list(range(1,len(token_times)+1))
    if [i for _,ids in chunks for i in ids]!=expected:
        raise ValueError('lost, duplicated or reordered tokens')
    if any(t<token_times[i-1] for t,ids in chunks for i in ids):
        raise ValueError('receipt precedes production')
    receives = [t for t,ids in chunks for _ in ids]
    return dict(production=stats(token_times),
                chunk=stats([t for t,_ in chunks]),
                assigned_receipt=stats(receives),
                delays=[a-b for a,b in zip(receives,token_times)])


def cases():
    regular=[12,24,36,48,60,72]
    irregular=[12,13,36,37,60,61]
    return dict(regular=compare(regular,[(t+3,[i]) for i,t in enumerate(regular,1)]),
                buffered=compare(regular,[(39,[1,2,3]),(75,[4,5,6])]),
                ambiguous=compare(irregular,[(39,[1,2,3]),(75,[4,5,6])]),
                one=compare([12],[(15,[1])]),empty=compare([],[]))


if __name__=='__main__':
    print(json.dumps(cases(),indent=2))
