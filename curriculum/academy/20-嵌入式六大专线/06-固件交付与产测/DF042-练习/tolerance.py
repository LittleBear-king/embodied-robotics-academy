from itertools import product

def evaluate(offset, residual, height, plane):
    if any(x is None for x in (offset,residual,height,plane)):
        return ('UNPROVEN',)
    if any(len(x)!=2 or any(type(n) is not int for n in x) or x[0]>x[1] for x in (offset,residual,height,plane)):
        return ('INVALID',)
    side = (offset[0]+residual[0],offset[1]+residual[1])
    stroke = (height[0]-plane[1],height[1]-plane[0])
    geom = -2 <= side[0] <= side[1] <= 2
    motion = 3 <= stroke[0] <= stroke[1] <= 6
    return ('PAPER_BOUNDED' if geom and motion else 'OUTSIDE_CONTRACT',side,stroke,geom,motion)

def check(got,want):
    if got!=want:
        raise RuntimeError(f'{got!r} != {want!r}')

def main():
    base = ((-1,1),(-1,1),(8,9),(3,5))
    fixed = (
        (base, ('PAPER_BOUNDED',(-2,2),(3,6),True,True)),
        (((-2,1),*base[1:]), ('OUTSIDE_CONTRACT',(-3,2),(3,6),False,True)),
        (((-1,2),*base[1:]), ('OUTSIDE_CONTRACT',(-2,3),(3,6),False,True)),
        ((*base[:3],(3,6)), ('OUTSIDE_CONTRACT',(-2,2),(2,6),True,False)),
        ((*base[:3],(2,5)), ('OUTSIDE_CONTRACT',(-2,2),(3,7),True,False)),
        ((*base[:3],None), ('UNPROVEN',)),
        (((2,1),*base[1:]), ('INVALID',)),
    )
    for args,want in fixed:
        check(evaluate(*args),want)
    n = 0
    for o,r,h,p in product(((-1,1),(0,2),(-2,0)), ((-1,1),(0,0)), ((7,8),(8,9),(9,10)), ((2,4),(3,5),(4,6))):
        corners = tuple((a+b,c-d) for a,b,c,d in product(o,r,h,p))
        x,z = tuple(v[0] for v in corners),tuple(v[1] for v in corners)
        side_ok,stroke_ok = all(abs(v)<=2 for v in x),all(v in range(3,7) for v in z)
        want=('PAPER_BOUNDED' if side_ok and stroke_ok else 'OUTSIDE_CONTRACT',(min(x),max(x)),(min(z),max(z)),side_ok,stroke_ok)
        check(evaluate(o,r,h,p),want)
        n+=1
    print(f'PASS fixed={len(fixed)} independent={n} corners={n*16} synthetic_only')

if __name__=='__main__':
    main()
