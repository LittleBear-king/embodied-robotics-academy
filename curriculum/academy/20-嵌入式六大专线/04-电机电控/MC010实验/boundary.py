"""Offline contract over inert records. No entry has side effects."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Plan:
    source:str
    sink:str
    steps:tuple[str,...]
    fallback:str
def audit(plan):
    issues=[]
    if plan.source!='fixture': issues.append('source')
    if plan.sink!='memory': issues.append('sink')
    if any(x not in {'encode','model','inspect'} for x in plan.steps): issues.append('operation')
    if not plan.steps: issues.append('empty')
    if plan.fallback!='stop': issues.append('fallback')
    return tuple(issues)
def simulate(plan, count):
    if audit(plan): return 'rejected',()
    if type(count) is not int or count<0: return 'invalid-count',()
    return 'synthetic',tuple(f'tick-{i}' for i in range(count))
if __name__=='__main__':
    print(simulate(Plan('fixture','memory',('model','inspect'),'stop'),3))
