from fractions import Fraction as Q


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def mv(a,b):
    return tuple(dot(row,b) for row in a)


def mm(a,b):
    return tuple(tuple(dot(row,col) for col in zip(*b)) for row in a)


def rank(rows):
    rows=[list(map(Q,row)) for row in rows]
    k=0
    for j in range(len(rows[0])):
        v=next((i for i in range(k,len(rows)) if rows[i][j]),None)
        if v is None:
            continue
        rows[k],rows[v]=rows[v],rows[k]
        pivot=rows[k][j]
        rows[k]=[x/pivot for x in rows[k]]
        for i in range(k+1,len(rows)):
            f=rows[i][j]
            rows[i]=[x-f*y for x,y in zip(rows[i],rows[k])]
        k+=1
    return k


def rows(c, dt):
    a=((1,dt),(0,1))
    return (c,mm((c,),a)[0])


def record(c,x,dt):
    return tuple(dot(r,x) for r in rows(c,dt))


def main():
    c=(1,0)
    dt=Q(1,2)
    assert rank(rows(c,dt))==2
    assert record(c,(2,4),dt)==(2,4)
    z0,z1=record(c,(2,4),dt)
    assert (z0,(z1-z0)/dt)==(2,4)
    print("PASS independent two-sample position reconstruction for noiseless constant velocity")
    c=(0,1)
    o=rows(c,dt)
    assert rank(o)==1 and mv(o,(1,0))==(0,0)
    assert record(c,(2,4),dt)==record(c,(-10,4),dt)==(4,4)
    assert rank(o+((1,0),))==2
    print("PASS velocity-only sensor misses position; one absolute datum supplies the null direction")
    assert rank(rows((1,0),Q(0)))==1
    for h in (Q(1,1000),Q(1,10)):
        o=rows((1,0),h)
        assert rank(o)==2
        assert mv(o,(0,1))==(0,h)
    print("PASS full rank at tiny nonzero time separation does not imply strong numerical information")
    fixed=((2,1),(2,1),(2,1))
    varied=((-1,1),(2,1),(5,1))
    assert rank(fixed)==1 and mv(fixed,(1,-2))==(0,0,0)
    assert rank(varied)==2 and mv(varied,(3,-4))==(-7,2,11)
    measured=mv(varied,(3,-4))
    a=(measured[2]-measured[0])/Q(6)
    assert (a,measured[1]-2*a)==(3,-4)
    print("PASS gain and bias require distinct calibration inputs, not copies")
    assert (-2)**2==2**2 and 2*2!=0
    assert (2**2,2)!=((-2)**2,-2)
    print("PASS local nonzero derivative does not resolve global square-measurement reflection")
    a=((1,dt),(0,1))
    x=(2,4)
    # Identical known increments in observed component cancel in the difference of candidates.
    du=(Q(1,8),Q(1,2))
    y=tuple(x+y for x,y in zip(mv(a,x),du))
    measured=(x[0],y[0])
    assert (measured[1]-measured[0]-du[0])/dt==4
    # If the extra increment is unknown, different initial speeds can yield same two points.
    x_alt=(2,3)
    du_alt=(Q(5,8),0)
    assert tuple(x+y for x,y in zip(mv(a,x_alt),du_alt))[0]==measured[1]
    print("PASS known input subtraction is not valid for an unmeasured nuisance increment")


if __name__=="__main__":
    main()

