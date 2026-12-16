from itertools import accumulate, product

import numpy as np


def scalar(a,b):
    if len(a) != len(b) or not a:
        raise ValueError("paired nonempty pages required")
    d = tuple((v-u)-(z-w) for u,v,w,z in zip(a,a[1:],b,b[1:]))
    r = (0,*accumulate(d))
    return d,r,(r[-1],max(map(abs,r)),sum(map(abs,d)))


def vector(a,b):
    if len(a) != len(b) or not a:
        raise ValueError("paired nonempty pages required")
    q = np.asarray(a,dtype=np.int64)-np.asarray(b,dtype=np.int64)
    r = q-q[0]
    d = np.diff(r)
    return tuple(d.tolist()),tuple(r.tolist()),(int(r[-1]),int(np.abs(r).max()),int(np.abs(d).sum()))


def need(ok,name):
    if not ok:
        raise RuntimeError(name)


def compare(a,b):
    first = scalar(a,b)
    need(first==vector(a,b),(a,b))
    d,r,(end,peak,total) = first
    need(abs(end)<=peak<=total,"inequality")
    need(sum(x for x in d if x>0)*2==total+end,"positive mass")
    need(sum(-x for x in d if x<0)*2==total-end,"negative mass")
    return first


def main():
    count = 0
    for vals in product(range(3),repeat=8):
        a = (0,*accumulate(vals[:4]))
        b = (0,*accumulate(vals[4:]))
        d,r,(last,peak,total) = compare(a,b)
        keep = (0,2,4)
        coarse = compare(tuple(a[i] for i in keep),tuple(b[i] for i in keep))
        need(coarse[0]==(sum(d[:2]),sum(d[2:])) and coarse[1]==tuple(r[i] for i in keep),"coarsen")
        need(coarse[2][0]==last and coarse[2][1]<=peak and coarse[2][2]<=total,"coarse bounds")
        count += 1
    a,b = (0,6,9,12),(0,4,8,12)
    known = ((2,-1,-1),(0,2,1,0),(0,2,4))
    need(compare(a,b)==known,"terminal cancellation")
    need(compare((0,6,10,14),b)==((2,0,0),(0,2,2,2),(2,2,2)),"retained residual")
    need(compare(tuple(v+20 for v in a),b)==known,"translation")
    need(compare((a[0],a[-1]),(b[0],b[-1]))==((0,),(0,0),(0,0,0)),"lost witnesses")
    need(compare((0,3,7,10),(0,4,6,10))[2]==(0,1,4),"same total different peak")
    need(compare(a[1:],b[1:])[1]==(0,-1,-2),"window rebasing")
    for fn in (scalar,vector):
        try:
            fn(a,b[:-1])
        except ValueError:
            pass
        else:
            raise RuntimeError("unequal pages accepted")
    print(f"paper only: {count} finite ledgers and 7 fixed controls")
    print("adjacent-first and NumPy prefix-first witnesses agree")


if __name__ == "__main__":
    main()
