"""对虚构部署观测做逐轴验收，不判断真实进程是否处于容器。"""
from dataclasses import dataclass
@dataclass(frozen=True)
class Observation:
    batch: str
    source: str
    values: dict

def compare(host, runtime, requirements):
    if host.batch != runtime.batch or host.source != 'baseline' or runtime.source != 'workload':
        raise ValueError('需同批次的基线与负载证据')
    table={}
    for key, relation in requirements.items():
        if relation not in ('same','different'):
            raise ValueError('unsupported relation')
        if host.values.get(key) is None or runtime.values.get(key) is None:
            table[key]='unverified'
        else:
            same=host.values[key]==runtime.values[key]
            table[key]='meet' if same==(relation=='same') else 'mismatch'
    return table

def verdict(table):
    if not table: raise ValueError('空合同')
    if 'mismatch' in table.values(): return 'rejected'
    if 'unverified' in table.values(): return 'pending'
    return 'accepted'

def effective_quota(parent, local):
    limits=[v for v in (parent,local) if v is not None]
    if any(v<=0 for v in limits): raise ValueError('额度必须为正')
    return min(limits,default=None)
