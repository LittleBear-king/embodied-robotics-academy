"""Abstract orientation cards; nothing is timed, actuated, or sent to a model."""
I = ((1,0,0),(0,1,0),(0,0,1))
RZ = ((0,-1,0),(1,0,0),(0,0,1))
RX = ((1,0,0),(0,0,-1),(0,1,0))


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def transpose(matrix):
    return tuple(zip(*matrix, strict=True))


def mul(a,b):
    return tuple(tuple(sum(i*j for i,j in zip(row,col,strict=True))
                       for col in transpose(b)) for row in a)


def powers(matrix,n):
    out=I
    for _ in range(n):
        out=mul(out,matrix)
    return out


def relative(reference, target):
    return mul(transpose(reference),target)


def main():
    for a,b in ((3,0),(0,3),(2,2),(1,3)):
        quarter=(b-a)%4
        result=relative(powers(RZ,a),powers(RZ,b))
        require(result==powers(RZ,quarter),"mod versus matrices")
        shifted=relative(powers(RZ,(a+1)%4),powers(RZ,(b+1)%4))
        require(shifted==result,"common world relabel")
        print(f"reference={a} target={b} relative_mod4={quarter}")
    require(mul(RX,RZ)!=mul(RZ,RX),"noncommutation witness")
    lhs=relative(mul(RX,RZ),mul(RX,RX))
    rhs=relative(RZ,RX)
    require(lhs==rhs,"left multiplication cancels")
    both_right=relative(mul(RZ,RX),mul(RX,RX))
    require(both_right==mul(mul(transpose(RX),rhs),RX) and both_right!=rhs,"right conjugates")
    require(relative(RZ,RX)!=relative(RX,RZ),"ordered labels")
    print("checks=mod_vs_matrices,common_left_cancels,common_right_conjugates,ordered_labels")


if __name__=="__main__":
    main()
