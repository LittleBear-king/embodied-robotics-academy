"""纯离线构造：虚拟鸭头的处理链；标准库，不读设备或网络。"""
from dataclasses import dataclass, replace
from collections import defaultdict, deque
@dataclass(frozen=True)
class E:
    name:str
    device:str
    boot:int
    producer:str
    seq:int
    point:str
    token:tuple|None=None  # 含源设备/启动/序号/尝试，教学约定：单播、无重传副本
def graph(rows):
    rows=list(rows); nodes={e.name:e for e in rows}
    if len(rows)!=len(nodes):raise ValueError("事件名重复")
    edges={e.name:{} for e in rows}; groups=defaultdict(list); tokens=defaultdict(list)
    def add(a,b,reason):edges[a].setdefault(b,[]).append(reason)
    for e in rows:
        groups[e.device,e.boot,e.producer].append(e)
        if e.token is not None: tokens[e.token].append(e)
    for stream in groups.values():
        stream.sort(key=lambda e:e.seq)
        for a,b in zip(stream,stream[1:]):
            if a.seq==b.seq: raise ValueError("同流序号重复")
            add(a.name,b.name,"单生产者序号")
    for k,evs in tokens.items():
        sends=[e for e in evs if e.point=="push_committed"]
        rxs=[e for e in evs if e.point=="pop_item"]
        if len(sends)>1 or len(rxs)>1: raise ValueError("配对键不唯一")
        if sends and rxs:add(sends[0].name,rxs[0].name,"入队提交到取同一项")
    indeg={n:0 for n in nodes}
    for out in edges.values():
        for b in out:indeg[b]+=1
    q=deque(k for k,v in indeg.items() if not v); count=0
    while q:
        a=q.popleft(); count+=1
        for b in edges[a]:
            indeg[b]-=1
            if not indeg[b]:q.append(b)
    if count!=len(nodes):raise ValueError("证据成环")
    return edges
def witness(g,a,b):
    if a not in g or b not in g:raise KeyError("未知事件")
    if a==b:return None  # 严格先于不含自身
    q=deque([a]); prev={a:None}
    while q:
        n=q.popleft()
        for m in g[n]:
            if m in prev:continue
            prev[m]=n
            if m==b:
                path=[]
                while prev[m] is not None:
                    p=prev[m]; path.append((p,m,g[p][m])); m=p
                return path[::-1]
            q.append(m)
    return None
def sample():
    k=("sensor",2,8,0)
    return [
        E("C","duck",1,"view",14,"pop_item",k),
        E("X","duck",1,"diag",1,"health"),
        E("B","duck",1,"rx",5,"push_committed",k),
        E("Y","duck",2,"rx",1,"health"),
        E("D","duck",1,"view",19,"publish_begin"),
        E("A","duck",1,"rx",4,"sample_seen")]
if __name__=="__main__":
    r=sample(); g=graph(r)
    assert [b for a,b,s in witness(g,"A","D")]==["B","C","D"]
    assert not witness(g,"X","D") and not witness(g,"D","X")
    assert not witness(g,"B","Y") and not witness(g,"Y","B")
    assert not witness(g,"A","A")
    assert g==graph(reversed(r))
    assert not witness(graph([e for e in r if e.name!="B"]),"A","D")
    for extra,msg in [
        (replace(r[2],name="Z",seq=6),"配对键不唯一"),
        (replace(r[2],name="Z",token=None),"同流序号重复")]:
        try:graph(r+[extra])
        except ValueError as e:assert str(e)==msg
        else:raise AssertionError(msg)
    cycle=[E("u","s",1,"t",1,"pop_item",("x",)),E("v","s",1,"t",2,"push_committed",("x",))]
    try:graph(cycle)
    except ValueError as e:assert str(e)=="证据成环"
    else:raise AssertionError("环未拦截")
    print("A -> D:",witness(g,"A","D"))
    print("D 与 X：双向均无可证路径；B 与 Y：启动不同，无桥。")
    print("行次反转、证据缺失、重复键、同流重号、成环检查通过。")
