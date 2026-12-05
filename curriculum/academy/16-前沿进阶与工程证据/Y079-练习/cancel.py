"""Inert paper labels only; no actions, tasks, models, devices, or clocks."""
from itertools import product

INIT='OPEN'
STOP=('PAPER_CANCELLED','PAPER_FINISHED')
TRANS={
 'OPEN':{'R':'REQUESTED','A':'OPEN','F':'PAPER_FINISHED'},
 'REQUESTED':{'R':'REQUESTED','A':'PAPER_CANCELLED','F':'PAPER_FINISHED'}
}

def must(ok,where):
    if not ok:
        raise RuntimeError(where)

def trace(events,expected):
    state=INIT
    result=[]
    for key,symbol in events:
        if key==expected and state not in STOP:
            state=TRANS[state][symbol]
        result.append(state)
    return tuple(result)

def point(prefix,expected):
    filtered=[s for k,s in prefix if k==expected]
    n=len(filtered)
    i=next((i for i,s in enumerate(filtered) if s=='R'),n)
    j=next((j for j,s in enumerate(filtered) if s=='A' and j>i),n)
    f=next((f for f,s in enumerate(filtered) if s=='F'),n)
    if min(j,f)<n:
        return 'PAPER_CANCELLED' if j<f else 'PAPER_FINISHED'
    return 'REQUESTED' if i<n else 'OPEN'

def main():
    k=('paper','old')
    new=('paper','new')
    g=lambda word: tuple((k,s) for s in word)
    must(trace(g('R'),k)==('REQUESTED',),'requested not terminal')
    must(trace(g('RFA'),k)==('REQUESTED','PAPER_FINISHED','PAPER_FINISHED'),'finish first')
    must(trace(g('RAF'),k)==('REQUESTED','PAPER_CANCELLED','PAPER_CANCELLED'),'ack first')
    must(trace(g('AAR'),k)==('OPEN','OPEN','REQUESTED'),'invalid order')
    must(trace(g('R')+((new,'A'),),k)==('REQUESTED','REQUESTED'),'identity')
    n=checks=0
    alphabet=((k,'R'),(k,'A'),(k,'F'),(new,'A'))
    for length in range(8):
        for stream in product(alphabet,repeat=length):
            a=trace(stream,k)
            b=tuple(point(stream[:j],k) for j in range(1,length+1))
            must(a==b,stream)
            for i,s in enumerate(a):
                if s in STOP:
                    must(all(x==s for x in a[i:]),(stream,i))
            n+=1
            checks+=length
    must((n,checks)==(21845,145636),(n,checks))
    print('request is not terminal; first qualified terminal result stays')
    print('RFA=finished; RAF=cancelled; wrong-era A cannot close the paper case')
    print(f'independent trace strings={n}; prefix checks={checks}')

if __name__=='__main__':
    main()
