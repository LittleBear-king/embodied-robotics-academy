"""Synthetic unit-event replay with separate offered, admitted and completed."""
from collections import Counter
import json
EVENTS=[(0,"s","arrive"),(0,"s","admit"),(1,"a","arrive"),(1,"a","admit"),
        (2,"b","arrive"),(2,"b","reject"),(3,"c","arrive"),(3,"c","admit"),
        (4,"s","complete"),(5,"a","complete"),(6,"d","arrive"),(6,"d","admit"),
        (7,"c","cancel"),(9,"d","complete"),(10,"e","arrive"),(10,"e","admit")]
def window(events,edges):
    edges=list(edges)
    if len(edges)<2 or any(a>=b for a,b in zip(edges,edges[1:])):raise ValueError("increasing edges")
    order=[t for t,_,_ in events]
    if order!=sorted(order):raise ValueError("monotonic times")
    state={}; j=0; rows=[]
    for a,b in zip(edges,edges[1:]):
        c=Counter()
        while j<len(events) and events[j][0]<b:
            t,k,kind=events[j]; old=state.get(k)
            required={"arrive":None,"admit":"arrive","reject":"arrive","complete":"admit","cancel":"admit"}
            if kind not in required or old!=required[kind]:raise ValueError("bad transition")
            state[k]=kind
            if t>=a:c[kind]+=1
            j+=1
        closing=sum(s=="admit" for s in state.values())
        opening=closing-c["admit"]+c["complete"]+c["cancel"]
        rows.append(dict(start=a,end=b,opening=opening,closing=closing,
          offered=c["arrive"],admitted=c["admit"],rejected=c["reject"],
          completed=c["complete"],canceled=c["cancel"],
          arrival_per_tick=c["arrive"]/(b-a), completion_per_tick=c["complete"]/(b-a)))
    return rows
if __name__=="__main__":
    print(json.dumps(window(EVENTS,[1,4,7,10,11]),indent=2))
