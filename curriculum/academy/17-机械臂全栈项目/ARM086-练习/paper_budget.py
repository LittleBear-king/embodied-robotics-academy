from dataclasses import dataclass
from fractions import Fraction as Q

LEVELS=(50,95,99,100)

@dataclass(frozen=True)
class Row:
    key: str
    release: int
    finished: int | None
    detail: str

@dataclass(frozen=True)
class Report:
    planned: int
    seen: int
    recorded: int
    missing_detail: int
    mean_seen: Q | None
    quantiles_seen: tuple[int | None,...]
    quantile_bounds: tuple[tuple[int | None,int | None],...]
    deadline_misses: tuple[int,int]

def rank(p,n):
    return (p*n+99)//100-1

def paired_delta(off,on):
    aa={r.key:r for r in off}
    bb={r.key:r for r in on}
    if (len(aa)!=len(off) or len(bb)!=len(on) or aa.keys()!=bb.keys()
            or any(aa[k].release != bb[k].release for k in aa)):
        raise ValueError('nonmatching classroom plans')
    differences=[bb[k].finished-aa[k].finished for k in aa
                 if aa[k].finished is not None and bb[k].finished is not None]
    return (len(differences),Q(sum(differences),len(differences)),max(differences)) if differences else (0,None,None)

def assess(plan,rows,enabled,deadline=40):
    if (type(deadline) is not int or deadline < 0 or type(enabled) is not bool
            or len(plan)!=len(set(plan))):
        raise ValueError('invalid budget contract')
    seen=set()
    values=[]
    logs=missed_logs=0
    for r in rows:
        if (r.key not in plan or r.key in seen or type(r.release) is not int or r.release<0
                or (r.finished is not None and (type(r.finished) is not int or r.finished<r.release))
                or r.detail not in (('recorded','missing') if enabled else ('disabled',))):
            raise ValueError('invalid budget record')
        seen.add(r.key)
        if r.finished is not None:
            values.append(r.finished-r.release)
        logs+=r.detail=='recorded'
        missed_logs+=r.detail=='missing'
    if seen != set(plan):
        raise ValueError('explicitly represent each planned row, even without a witness')
    values.sort()
    n,k=len(plan),len(values)
    unknown=n-k
    misses=sum(v>deadline for v in values)
    bounds=[]
    for p in LEVELS:
        if not n:
            bounds.append((None,None))
            continue
        i=rank(p,n)
        bounds.append((0 if i<unknown else values[i-unknown],values[i] if i<k else None))
    return Report(n,k,logs,missed_logs,Q(sum(values),k) if k else None,
                  tuple(values[rank(p,k)] if k else None for p in LEVELS),
                  tuple(bounds),(misses,misses+unknown))
