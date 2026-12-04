"""Recompute fixed-task paired estimates, interval and perturbations; stdlib only."""
from __future__ import annotations
from pathlib import Path
import csv,math,random,statistics
ROOT=Path(__file__).resolve().parent
TASKS=('delay_heavy','delay_light','fast_heavy','fast_light')
METHODS=('soft','sharp'); IDS=tuple(range(8))
def read(rows):
    pairs={}
    for r in rows:
        t=r['task']; k=int(r['seed']); m=r['method']
        if t not in TASKS or k not in IDS or m not in METHODS:raise ValueError("unknown design cell")
        v=float(r['score']); mae=float(r['mae'])
        if not math.isfinite(v) or not math.isfinite(mae) or mae<0 or abs(v-(1-mae/.12))>1e-10:raise ValueError("invalid metric")
        spec=(float(r['ref1']),float(r['ref2']),float(r['pulse']),int(r['disturbance_step']))
        if not all(math.isfinite(x) for x in spec):raise ValueError("invalid scenario")
        cell=pairs.setdefault((t,k),{})
        if m in cell: raise ValueError("duplicate record")
        cell[m]=(v,spec)
    for t in TASKS:
        for k in IDS:
            cell=pairs.get((t,k),{})
            if set(cell)!=set(METHODS) or cell['sharp'][1]!=cell['soft'][1]:raise ValueError("incomplete or not paired")
            if cell['sharp'][1]!=pairs[TASKS[0],k]['sharp'][1]:raise ValueError("scenario differs across tasks")
    return {key:tuple(cell[m][0] for m in METHODS) for key,cell in pairs.items()}
def iqm(x):
    a=sorted(x)
    if not a or len(a)%4:raise ValueError("teaching fixture requires n multiple of four")
    k=len(a)//4;return statistics.fmean(a[k:-k])
def diff(x):
    z=list(x);return iqm([b for a,b in z])-iqm([a for a,b in z])
def quantile(x,p):
    x=sorted(x);i=p*(len(x)-1);lo=math.floor(i);f=i-lo
    return (1-f)*x[lo]+f*x[min(lo+1,len(x)-1)]
def estimate(table,reps=5000,seed=2401):
    r=random.Random(seed);draws=[]
    for _ in range(reps):
        blocks=r.choices(IDS,k=len(IDS))
        draws.append(diff(table[t,k] for k in blocks for t in TASKS))
    return diff(table[t,k] for k in IDS for t in TASKS),quantile(draws,.025),quantile(draws,.975)
def main():
    with (ROOT/'scores.csv').open() as f:table=read(csv.DictReader(f))
    for t in TASKS:
        pairs=[table[t,k] for k in IDS]
        print(t, 'mean delta',f"{statistics.fmean(b-a for a,b in pairs):.6f}",'wins',sum(b>a for a,b in pairs))
    print('soft/sharp IQM',*[f'{iqm([v[i] for v in table.values()]):.6f}' for i in (0,1)])
    print('IQM contrast, 95% percentile interval (paired scenario blocks; fixed tasks)',*[f'{v:.6f}' for v in estimate(table)])
    print('IQM of paired deltas (different question)',f'{iqm([b-a for a,b in table.values()]):.6f}')
if __name__=='__main__':main()
