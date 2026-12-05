from heapq import heappop,heappush
from fractions import Fraction as F
from pathlib import Path
import json


def search(nodes,edges,start,goal,threshold,weight):
    w=F(weight)
    if w<0 or start not in nodes or goal not in nodes:
        raise ValueError('query outside classroom scope')
    outgoing={x:[] for x in nodes}
    for i,j,length in edges:
        if length<=0 or i not in nodes or j not in nodes:
            raise ValueError('invalid edge')
        outgoing[i].append((j,length))
    queue=[(F(0),(start,),0,0)]
    best={start:(F(0),(start,))}
    while queue:
        total,path,distance,penalty=heappop(queue)
        here=path[-1]
        if (total,path)!=best[here]:
            continue
        if here==goal:
            return {'state':'found','path':path,'length':distance,'penalty':penalty,
                    'cost':total,'bottleneck':min(nodes[t] for t in path)}
        for there,l in outgoing[here]:
            q=max(0,threshold-nodes[there])
            new=(total+l+w*q,path+(there,))
            if there not in best or new<best[there]:
                best[there]=new
                heappush(queue,(*new,distance+l,penalty+q))
    return {'state':'unreachable'}


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    print(json.dumps({str(w):search(c['nodes'],c['edges'],'s','g',c['threshold'],w) for w in c['weights']},
                     sort_keys=True,default=str))
