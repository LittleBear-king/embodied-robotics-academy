"""Two-dimensional SVD geometry of synthetic local maps, no numerical dependencies."""
import argparse
import math
import unittest
from pathlib import Path

U=((3/5,-4/5),(4/5,3/5))
V=((5/13,-12/13),(12/13,5/13))


def tr(a):
    return tuple(zip(*a))


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def mv(a,x):
    return tuple(dot(row,x) for row in a)


def mm(a,b):
    return tuple(tuple(dot(row,col) for col in tr(b)) for row in a)


def fixture(first, second):
    return mm(mm(U,((first,0),(0,second))),tr(V))


def axis_info(a):
    """For these sized, controlled fixtures; not a production-accuracy SVD routine."""
    g=mm(tr(a),a)
    xx, xy, yy=g[0][0],g[0][1],g[1][1]
    theta=math.atan2(2*xy,xx-yy)/2
    v=(math.cos(theta),math.sin(theta))
    z=(-v[1],v[0])
    out=[]
    for vec in (v,z):
        x=mv(a,vec)
        s=math.hypot(*x)
        out.append((s,vec,None if s<1e-12 else tuple(t/s for t in x)))
    return out


def draw(path):
    j=fixture(3,1)
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 420">',
         '<title>Right input directions and left output ellipse axes of a synthetic Jacobian</title>',
         '<rect width="820" height="420" fill="white"/>']
    for cx, scale, matrix, label, vectors in (
            (205,118,((1,0),(0,1)),"Input unit circle",[(1,x) for x in tr(V)]),
            (615,48,j,"Output ellipse",list(zip((3,1),tr(U))))):
        def pix(x):
            return cx+scale*x[0],210-scale*x[1]
        out.append(f'<text x="{cx-150}" y="39" font-size="20">{label}</text>')
        out.append(f'<path d="M{cx-160} 210h320 M{cx} 50v320" fill="none" stroke="#999"/>')
        xy=[pix(mv(matrix,(math.cos(i*math.tau/360),math.sin(i*math.tau/360)))) for i in range(360)]
        points=' '.join(f'{x:.4f},{y:.4f}' for x,y in xy)
        out.append(f'<polygon points="{points}" fill="#eef4fa" stroke="#304e68" stroke-width="2"/>')
        for i,((s,vec),color) in enumerate(zip(vectors,('#bc391f','#167369')),1):
            x1,y1=pix(tuple(-s*t for t in vec))
            x2,y2=pix(tuple(s*t for t in vec))
            out.append(f'<line x1="{x1:.4f}" y1="{y1:.4f}" x2="{x2:.4f}" y2="{y2:.4f}" stroke="{color}" stroke-width="3"/>')
            out.append(f'<text x="{x2+5:.4f}" y="{y2-5:.4f}" fill="{color}" font-size="17">{"v" if cx<400 else "u"}{i}</text>')
    out.append('<text x="225" y="398">Panel scales differ; compare vectors in their own coordinates.</text></svg>')
    with path.open('x',encoding='utf-8') as f:
        f.write('\n'.join(out)+'\n')


class Evidence(unittest.TestCase):
    def test_hand_matrix_and_distinct_left_right_axes(self):
        j=fixture(3,1)
        for actual,expected in zip(j,((93/65,88/65),(24/65,159/65))):
            self.assertLess(math.dist(actual,expected),1e-12)
        for n,(s,v,u) in enumerate(axis_info(j)):
            self.assertAlmostEqual(s,(3,1)[n])
            self.assertAlmostEqual(abs(dot(v,tr(V)[n])),1.)
            self.assertAlmostEqual(abs(dot(u,tr(U)[n])),1.)
            self.assertAlmostEqual(dot(mv(j,v),u),s)
            self.assertAlmostEqual(dot(mv(tr(j),u),v),s)
        self.assertGreater(math.dist(tr(U)[0],tr(V)[0]),.24)

    def test_circle_identity_and_length_bounds(self):
        j=fixture(3,1)
        for i in range(360):
            t=math.tau*i/360
            x=(math.cos(t),math.sin(t))
            y=mv(j,x)
            a,b=mv(tr(U),y)
            self.assertAlmostEqual((a/3)**2+b*b,1.,places=12)
            self.assertGreaterEqual(math.hypot(*y),1-1e-12)
            self.assertLessEqual(math.hypot(*y),3+1e-12)

    def test_rank_deficiency_has_null_direction_and_segment(self):
        j=fixture(3,0)
        a,b=axis_info(j)
        self.assertAlmostEqual(a[0],3.)
        self.assertLess(b[0],1e-12)
        self.assertIsNone(b[2])
        self.assertLess(math.hypot(*mv(j,tr(V)[1])),1e-12)
        for i in range(360):
            x=(math.cos(i/13),math.sin(i/13))
            y=mv(j,x)
            self.assertAlmostEqual(dot(tr(U)[1],y),0.,places=12)
        self.assertGreater(math.hypot(*tr(U)[1]),.99)

    def test_repeated_values_admit_distinct_rotated_bases(self):
        j=fixture(2,2)
        for basis in (V,((1,0),(0,1)),((.6,-.8),(.8,.6))):
            a,b=map(lambda x:mv(j,x),tr(basis))
            self.assertAlmostEqual(math.hypot(*a),2.)
            self.assertAlmostEqual(math.hypot(*b),2.)
            self.assertAlmostEqual(dot(a,b),0.)

    def test_reflection_does_not_make_negative_singular_value(self):
        j=fixture(3,-1)
        self.assertLess(j[0][0]*j[1][1]-j[0][1]*j[1][0],0.)
        a,b=axis_info(j)
        self.assertAlmostEqual(a[0],3.)
        self.assertAlmostEqual(b[0],1.)
        self.assertAlmostEqual(dot(mv(j,b[1]),b[2]),1.)

    def test_permute_right_and_left_vectors_without_pairing_fails(self):
        j=fixture(3,1)
        for n in (0,1):
            self.assertGreater(math.dist(mv(j,tr(U)[n]),tuple((3,1)[n]*x for x in tr(V)[n])),.5)


def show():
    for a,b in ((3,1),(3,0),(2,2),(3,-1)):
        info=axis_info(fixture(a,b))
        print(f'case ({a},{b}) : sigmas={[round(v[0],12) for v in info]}')
        for s,v,u in info:
            print('  v=',tuple(round(x,9) for x in v),'u=',None if u is None else tuple(round(x,9) for x in u))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--test',action='store_true')
    p.add_argument('--svg',type=Path)
    args=p.parse_args()
    if args.test:
        unittest.main(argv=['axes.py'],verbosity=2)
    else:
        show()
        if args.svg:
            draw(args.svg)
