"""WM031 fictional 2D cutout layers, integer coordinate bookkeeping."""
from itertools import product
I=((1,0),(0,1),(0,0))
R=((0,-1),(1,0),(0,0))
T=((1,0),(0,1),(2,-1))
M=((-1,0),(0,1),(0,0))

def move(t,p):
    (a,b),(c,d),(e,f)=t
    x,y=p
    return a*x+b*y+e,c*x+d*y+f

def compose(parent,local):
    ex,ey,o=(move(parent,move(local,p)) for p in [(1,0),(0,1),(0,0)])
    return ((ex[0]-o[0],ey[0]-o[0]),(ex[1]-o[1],ey[1]-o[1]),o)

def fold(path,p):
    total=I
    for edge in path:
        total=compose(total,edge)
    return move(total,p)

def point_scan(path,p):
    for edge in reversed(path):
        p=move(edge,p)
    return p

def find_path(root, nodes, end):
    edges=[]
    visited=set()
    cur=end
    while cur!=root:
        if cur in visited or cur not in nodes:
            raise ValueError("cycle or disconnected lineage")
        visited.add(cur)
        parent,edge=nodes[cur]
        edges.append(edge)
        cur=parent
    return edges[::-1]

def require(ok):
    if not ok:
        raise RuntimeError("WM031 check failed")

def main():
    n=0
    for depth in range(6):
        for path in product((I,R,T,M),repeat=depth):
            for p in product(range(-1,2),repeat=2):
                require(fold(path,p)==point_scan(path,p))
                n+=1
    tree={"upper":("page",T),"motif":("upper",R),"mirror":("page",M)}
    require(find_path("page",tree,"motif")==[T,R])
    require(fold([T,R],(1,0))!=(fold([R,T],(1,0))))
    require(fold(find_path("page",tree,"motif"),(1,0))!=(fold([R],(1,0))))
    for bad in ({"a":("b",T),"b":("a",R)},{"a":("missing",I)}):
        try: find_path("page",bad,"a")
        except ValueError: continue
        raise RuntimeError("invalid lineage accepted")
    print("composed / per-edge point route:",n)
    print("order, lost ancestor, cycle and disconnected lineage: passed")
if __name__=="__main__":
    main()
