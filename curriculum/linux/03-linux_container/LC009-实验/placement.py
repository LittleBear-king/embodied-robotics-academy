"""虚构放置拓扑的故障传播集合。不是安全分析器。"""
from dataclasses import dataclass
@dataclass(frozen=True)
class Workload:
    name:str
    kernel:str
    node:str
    store:str

def affected(workloads, axis, value):
    if axis not in ('kernel','node','store'):
        raise ValueError('unsupported axis')
    outcomes={w.name for w in workloads if getattr(w,axis)==value}
    if not outcomes:
        raise ValueError('domain absent')
    return outcomes

def boot_compat(workload, required_kernel, observed):
    if workload.kernel not in observed: return 'unverified'
    return 'match' if required_kernel==observed[workload.kernel] else 'mismatch'

def budget(workloads, demand, capacities):
    total={}
    for w in workloads:
        cpu,mem=demand[w.name]
        if cpu < 0 or mem < 0: raise ValueError('negative demand')
        prev=total.get(w.node,(0,0))
        total[w.node]=(prev[0]+cpu,prev[1]+mem)
    return {node: (used,tuple(a<=b for a,b in zip(used, capacities[node])))
            for node,used in total.items()}
