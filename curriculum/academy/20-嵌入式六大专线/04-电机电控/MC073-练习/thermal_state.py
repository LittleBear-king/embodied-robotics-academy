"""In-memory synthetic thermal state graph; no devices, clocks, or commands."""
from itertools import product

# Warning is a hysteretic bit. Stop is a separate latch with explicit reset.
def step(state, x, reset=False):
    warn, stop = state
    if x is None:
        return state, 'UNKNOWN'
    warn = x >= (3 if warn else 5)
    stop = x >= 8 or (stop and not (reset and x <= 4))
    return (warn,stop),'QUALIFIED'

def replay(track):
    state = False,False
    out = []
    for x,reset in track:
        state, quality = step(state,x,reset)
        out.append((*state,quality))
    return tuple(out)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

R0 = False,False,'QUALIFIED'
R1 = True,False,'QUALIFIED'
R2 = True,True,'QUALIFIED'
R3 = False,True,'QUALIFIED'
eq(replay([(v,False) for v in [4,5,4,3,2,4]]),(R0,R1,R1,R1,R0,R0))
eq(replay([(9,False),(2,False),(2,True)]),(R2,R3,R0))
eq(replay([(8,True),(5,True),(4,True)]),(R2,R2,R1))
eq(replay([(8,False),(None,True),(2,False)]),(R2,(True,True,'UNKNOWN'),R3))
eq(replay([(None,False)]),((False,False,'UNKNOWN'),))
eq(replay([(5,False),(3,False),(2,False)]),(R1,R1,R0))
eq(replay([(8,False),(4,False),(5,True)]),(R2,R2,R2))

# Table authored as a separate categorical graph. States 0..3 are
# quiet/unlatched, warning/unlatched, quiet/latched, warning/latched.
bits=[(False,False),(True,False),(False,True),(True,True)]
entries=[(0,True),(2,False),(3,True),(4,True),(5,True),(7,False),
         (8,False),(8,True),(None,True)]
graph=[
  (0,0,0,0,1,1,3,3,0),
  (0,0,1,1,1,1,3,3,1),
  (0,2,0,0,3,3,3,3,2),
  (0,2,1,1,3,3,3,3,3),
]
count=0
for initial in range(4):
    for ids in product(range(len(entries)),repeat=4):
        model=initial
        state=bits[initial]
        for idx in ids:
            model=graph[model][idx]
            state,quality=step(state,*entries[idx])
            eq((state,quality),(bits[model],'UNKNOWN' if idx==8 else 'QUALIFIED'))
        count+=1
print(f'MC073: 7 frozen traces; {count} independent graph paths passed')
