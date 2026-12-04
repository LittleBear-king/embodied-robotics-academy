"""固定区间账本；同一资源的重叠区间取并集。单位毫秒。"""
import json


def union(intervals):
    total=0
    end=None
    for a,b in sorted(intervals):
        cut=a if end is None else max(a,end)
        total+=max(0,b-cut)
        end=b if end is None else max(end,b)
    return total


def account(rows):
    groups={'prefill':[],'decode':[]}
    seen=set()
    for req,stage,a,b,n in rows:
        if stage not in groups or a<0 or b<=a or not isinstance(n,int) or n<1:
            raise ValueError('invalid stage row')
        key=req,stage,a,b
        if key in seen: raise ValueError('duplicate')
        seen.add(key)
        groups[stage].append((a,b,n))
    def report(ledger):
        active=union((a,b) for a,b,_ in ledger)
        work=sum(n for _,_,n in ledger)
        return dict(tokens=work, active_ms=active,
                    per_active_s=1000*work/active if active else None)
    whole=[r for ledger in groups.values() for r in ledger]
    span=max(b for _,b,_ in whole)-min(a for a,_,_ in whole) if whole else 0
    out=report(groups['decode'])['tokens']
    return dict(prefill=report(groups['prefill']),decode=report(groups['decode']),
                shared_busy_ms=union((a,b) for a,b,_ in whole),span_ms=span,
                output_per_elapsed_s=1000*out/span if span else None)


def cases():
    serial=[('a','prefill',0,8,24),('a','decode',10,30,4)]
    overlap=serial+[('b','prefill',5,10,15),('b','decode',12,30,3)]
    return dict(serial=account(serial),overlap=account(overlap),
                cache=account([('a','prefill',0,8,12),serial[1]]),
                no_output=account(serial[:1]),empty=account([]))


if __name__=='__main__':
    print(json.dumps(cases(),indent=2))
