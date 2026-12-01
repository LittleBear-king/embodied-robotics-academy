"""Tiny exact Kronecker/vectorization experiment. Standard library, synthetic."""
import unittest


def shape(x):
    if not x or not x[0] or any(len(row)!=len(x[0]) for row in x):
        raise ValueError("expected nonempty rectangular matrix")
    return len(x),len(x[0])


def trans(x):
    return [list(col) for col in zip(*x)]


def mm(a,b):
    n,p=shape(a)
    p2,m=shape(b)
    if p!=p2:
        raise ValueError("inner dimensions differ")
    return [[sum(a[i][k]*b[k][j] for k in range(p)) for j in range(m)] for i in range(n)]


def kron(a,b):
    ar,ac=shape(a)
    br,bc=shape(b)
    return [[a[i//br][j//bc]*b[i%br][j%bc] for j in range(ac*bc)] for i in range(ar*br)]


def vec(x,order):
    if order not in ("col","row"):
        raise ValueError("unsupported ordering")
    return [v for line in (trans(x) if order=="col" else x) for v in line]


def unvec(v,m,n,order):
    if not m>0 or not n>0 or len(v)!=m*n or order not in ("col","row"):
        raise ValueError("invalid shape or ordering")
    if order=="row":
        return [v[i*n:(i+1)*n] for i in range(m)]
    return [[v[j*m+i] for j in range(n)] for i in range(m)]


def mv(a,v):
    return [row[0] for row in mm(a,[[value] for value in v])]


def operator(a,b,order):
    if order=="col":
        return kron(trans(b),a)
    if order=="row":
        return kron(a,trans(b))
    raise ValueError("unsupported ordering")


A = [[1,2,0],[0,-1,3]]
X = [[2,7],[4,11],[5,13]]
B = [[1,0,2,-1],[0,1,1,3]]
C = [[1,0],[0,1],[2,-1]]
Z = [[1,2,3,4],[5,6,7,8]]
D = [[1,0],[0,1],[0,0],[2,-1]]


class Lab(unittest.TestCase):
    def test_rectangular_case_one(self):
        y=[[10,29,49,77],[11,28,50,73]]
        self.assertEqual(mm(mm(A,X),B),y)
        self.assertEqual(shape(operator(A,B,"col")),(8,6))
        self.assertEqual(mv(operator(A,B,"col"),vec(X,"col")),vec(y,"col"))

    def test_rectangular_case_two_and_row_operator(self):
        y=[[9,-2],[21,-2],[-3,-2]]
        self.assertEqual(mm(mm(C,Z),D),y)
        for order in ("row","col"):
            self.assertEqual(shape(operator(C,D,order)),(6,8))
            self.assertEqual(mv(operator(C,D,order),vec(Z,order)),vec(y,order))

    def test_bad_input_layout_has_correct_length_and_wrong_answer(self):
        wrong=mv(operator(A,B,"col"),vec(X,"row"))
        self.assertEqual(len(wrong),8)
        self.assertEqual(unvec(wrong,2,4,"col"),[[16,21,53,47],[5,34,44,97]])
        self.assertEqual(unvec(wrong,2,4,"col"),mm(mm(A,[[2,11],[7,5],[4,13]]),B))
        self.assertNotEqual(unvec(wrong,2,4,"col"),mm(mm(A,X),B))

    def test_wrong_output_reshape_alone_is_also_silent(self):
        cols=mv(operator(A,B,"col"),vec(X,"col"))
        self.assertEqual(unvec(cols,2,4,"row"),[[10,11,29,28],[49,50,77,73]])
        self.assertEqual(unvec(cols,2,4,"col"),mm(mm(A,X),B))

    def test_basis_signature_and_accidental_blind_spot(self):
        basis=[[0,0],[0,0],[1,0]]
        self.assertEqual(mv(operator(A,B,"col"),vec(basis,"col")),[0,3,0,0,0,6,0,-3])
        homogeneous=[[1,1],[1,1],[1,1]]
        self.assertEqual(vec(homogeneous,"col"),vec(homogeneous,"row"))

    def test_layout_roundtrip_and_reshape_shape_guard(self):
        for order in ("row","col"):
            self.assertEqual(unvec(vec(X,order),3,2,order),X)
        self.assertEqual(shape(unvec(vec(X,"col"),2,3,"col")),(2,3))
        with self.assertRaises(ValueError):
            unvec(vec(X,"col"),3,3,"col")


if __name__=="__main__":
    for label,a,x,b in (("case-1",A,X,B),("case-2",C,Z,D)):
        y=mm(mm(a,x),b)
        print(label, "A/X/B", [shape(v) for v in (a,x,b)],
              "operator", shape(operator(a,b,"col")), "Y", y, flush=True)
    print("case-1 mixed order",unvec(mv(operator(A,B,"col"),vec(X,"row")),2,4,"col"),
          flush=True)
    unittest.main(verbosity=2)
