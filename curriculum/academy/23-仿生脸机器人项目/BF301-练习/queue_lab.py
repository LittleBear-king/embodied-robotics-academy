"""离散时钟模型：同一毫秒先投递，再消费；每次启动后30ms虚拟服务完成。无任何外部依赖。"""
from collections import deque
from math import ceil
import json


def trial(policy, *, ttl=None):
    assert policy in ('fifo','latest')
    q, report = deque(), dict(produced=0, replaced=0, expired=0, served=[], peak=0)
    for t in range(451):
        if t <= 90 and t % 10 == 0:
            report['produced'] += 1
            if policy == 'latest':
                report['replaced'] += len(q)
                q.clear()
            q.append(t)
            report['peak'] = max(report['peak'], len(q))
        if t % 30 == 0 and q:
            born = q.popleft()
            # TTL applies at dispatch, not at completion. Strictly greater is rejected.
            if ttl is not None and t-born > ttl:
                report['expired'] += 1
            else:
                report['served'].append(dict(origin=born, dispatch=t, done=t+30, age=t+30-born))
    assert not q
    return report


def describe(r):
    ages=sorted(x['age'] for x in r['served'])
    return dict(produced=r['produced'], completed=len(ages), replaced=r['replaced'], expired=r['expired'],
                peak_pending=r['peak'], completion_age_median_nearest=ages[ceil(.5*len(ages))-1] if ages else None,
                completion_age_max=max(ages) if ages else None)

if __name__ == '__main__':
    print(json.dumps({key:describe(trial(p,ttl=ttl)) for key,p,ttl in
        [('fifo','fifo',None),('latest','latest',None),('fifo_ttl20','fifo',20)]}, indent=2))
