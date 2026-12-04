"""Two independent clocks from fictional offline greenhouse records."""
import json
FIXTURE=[
    ("e0", "boot-a", 10, 1000),
    ("e2", "boot-a", 30, 1020),
    ("e1", "boot-a", 20, 1040),
    ("e3", "boot-a", 40, 1040),
    ("e4", "boot-b", 5, 1100),
    ("e5", "boot-b", 10, 1119),
]
def audit(rows):
    seen=set()
    previous_receive=None
    max_sample={}
    receive_order=[]
    sample_order={}
    late=[]
    gaps=[]
    for event,session,sample,receive in rows:
        if type(event) is not str or not event or type(session) is not str or not session:
            raise ValueError("missing identity")
        if event in seen: raise ValueError("duplicate event")
        if any(type(v) is not int or v<0 for v in (sample,receive)):
            raise ValueError("expected nonnegative integer tick")
        if previous_receive is not None:
            if receive<previous_receive: raise ValueError("receive clock regressed")
            gaps.append(receive-previous_receive)
        if sample<max_sample.get(session,sample): late.append(event)
        max_sample[session]=max(sample,max_sample.get(session,sample))
        sample_order.setdefault(session,[]).append((sample,event))
        receive_order.append(event)
        previous_receive=receive
        seen.add(event)
    return dict(receive_order=receive_order,
                sample_order={k:[event for _,event in sorted(v)] for k,v in sample_order.items()},
                earlier_than_seen=late, receive_gaps_ms=gaps)
if __name__=="__main__": print(json.dumps(audit(FIXTURE),indent=2))
