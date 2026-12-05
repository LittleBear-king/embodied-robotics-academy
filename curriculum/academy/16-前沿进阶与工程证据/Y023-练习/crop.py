from itertools import product
from fractions import Fraction as Q

def forward(x, left, size, dest, pad):
    return (x-left+Q(1,2))*Q(dest,size)-Q(1,2)+pad

def inverse(y,left,size,dest,pad):
    return left+(y-pad+Q(1,2))*Q(size,dest)-Q(1,2)

def interval_oracle(x,left,size,dest,pad):
    src_low,src_high = left-Q(1,2), left+size-Q(1,2)
    dst_low,dst_high = pad-Q(1,2),pad+dest-Q(1,2)
    lam = Q(x-src_low,src_high-src_low)
    return (1-lam)*dst_low+lam*dst_high

def valid(y,dest,pad):
    return pad-Q(1,2) <= y < pad+dest-Q(1,2)

def require(got,expected):
    if got != expected:
        raise SystemExit(f"{got!r} != {expected!r}")

def main():
    ax,ay = (2,4,8,3),(1,4,2,2)
    require((forward(5,*ax),forward(Q(9,4),*ay)),(Q(19,2),Q(19,8)))
    require((forward(4,*ax),forward(3,*ay)),(Q(15,2),Q(11,4)))
    require(((Q(19,2)-Q(15,2))/16,(Q(19,8)-Q(11,4))/3),(Q(1,8),Q(-1,8)))
    require((2*(5-2)+3,Q(1,2)*(Q(9,4)-1)+2),(9,Q(21,8)))
    require((valid(Q(5,2),8,3), valid(Q(21,2),8,3), valid(2,8,3)),(True,False,False))
    require(inverse(9,*ax),Q(19,4))
    require(forward(0,0,4,1,0),Q(-3,8))
    require(inverse(0,0,4,1,0),Q(3,2))
    require(forward(3,1,4,4,0),2)
    n=0
    for left,size,dest,pad,x2 in product(range(4),range(1,9),range(1,9),range(4),range(-5,31)):
        x=Q(x2,2)
        y=forward(x,left,size,dest,pad)
        require(y,interval_oracle(x,left,size,dest,pad))
        require(inverse(y,left,size,dest,pad),x)
        require(valid(y,dest,pad),left-Q(1,2)<=x<left+size-Q(1,2))
        n+=1
    require(n,36864)
    print("9 anchors; 36864 independent boundary-weight and support checks")
    print("K'=(16,3,15/2,11/4); projected=(19/2,19/8); direction=(1/8,-1/8,1)")

if __name__ == "__main__":
    main()
