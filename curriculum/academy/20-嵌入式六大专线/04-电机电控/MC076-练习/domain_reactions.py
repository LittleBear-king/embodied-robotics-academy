"""Paper-only voltage domain state graph, no devices, clocks, inputs, or actions."""
from itertools import product

def step(state, values):
    c,d,n = values
    if any(x is None for x in values):
        return state,'UNKNOWN'
    reset, inhibit, count = state
    if c<=2:
        reset, count = True,0
    elif c>=4 and reset:
        count += 1
        if count>=2:
            reset,count=False,0
    else:
        count=0
    if d<=3:
        inhibit=True
    elif d>=5:
        inhibit=False
    return (reset,inhibit,count), ('PROTECTED' if reset or inhibit else
                                  'LINK_UNKNOWN' if not n else 'CANDIDATE_ONLY')

def play(rows):
    state=(False,False,0)
    out=[]
    for row in rows:
        state,label=step(state,row)
        out.append((state,label))
    return tuple(out)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

A=(False,False,0)
B=(True,False,0)
C=(True,False,1)
D=(False,True,0)
eq(play([(2,5,1),(4,5,1),(4,5,1)]),((B,'PROTECTED'),(C,'PROTECTED'),(A,'CANDIDATE_ONLY')))
eq(play([(4,3,1),(4,4,1),(4,5,1)]),((D,'PROTECTED'),(D,'PROTECTED'),(A,'CANDIDATE_ONLY')))
eq(play([(2,3,0),(4,5,0),(4,5,0)]),(((True,True,0),'PROTECTED'),(C,'PROTECTED'),(A,'LINK_UNKNOWN')))
eq(play([(2,5,1),(4,5,1),(3,5,1),(4,5,1)]),((B,'PROTECTED'),(C,'PROTECTED'),(B,'PROTECTED'),(C,'PROTECTED')))
eq(play([(2,5,1),(4,5,1),(None,5,1),(4,5,1)]),((B,'PROTECTED'),(C,'PROTECTED'),(C,'UNKNOWN'),(A,'CANDIDATE_ONLY')))

# Separate categorical transition tables. Resolve neither through the production branch tests.
# Controller index: running, reset/no qualifying sample, reset/one qualifying sample.
logic=((1,0,0),(1,1,2),(1,1,0))
driver=((1,0,0),(1,1,0)) # rows unblocked/blocked, cols fall/hold/release
cvals=(2,3,4)
dvals=(3,4,5)
count=0
for ticks in product(tuple(product(range(3),range(3),range(2))),repeat=4):
    c=d=0
    want=[]
    for i,j,n in ticks:
        c,d=logic[c][i],driver[d][j]
        label={(False,0):'LINK_UNKNOWN',(False,1):'CANDIDATE_ONLY',
               (True,0):'PROTECTED',(True,1):'PROTECTED'}[(bool(c or d),n)]
        want.append(((bool(c),bool(d),int(c==2)),label))
    eq(play([(cvals[i],dvals[j],n) for i,j,n in ticks]),tuple(want))
    count+=1
print(f'MC076: 5 fixed histories; {count} independent table histories passed')
