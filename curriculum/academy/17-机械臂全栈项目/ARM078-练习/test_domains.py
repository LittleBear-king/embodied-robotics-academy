from dataclasses import replace
from fractions import Fraction as Q
from itertools import product
from unittest import TestCase

from paper_domains import Scene, Labels, build, audit_change

def independent(s):
    tile = set(range(-s.width,s.width+1))
    aperture_interior = set(range(1-s.opening,s.opening))
    gap = min(Q(abs(i-j),2) for i,j in product(tile,(-s.opening,s.opening)))
    if 0 in tile and not tile <= aperture_interior:
        gap = -Q(max(abs(i) for i in tile if i not in aperture_interior)-s.opening,2)
    pixels = {Q((i-2*s.shift)*s.scale,2) for i in tile}
    frame_pixels = pixels.intersection({Q(i,2) for i in range(-16,17)})
    marked = max(pixels)
    obstructed = set() if s.mask is None else {Q(i,2) for i in range(2*s.mask[0],2*s.mask[1]+1)}
    return Labels(gap, tile <= aperture_interior, (min(pixels), max(pixels)),
                  (min(frame_pixels),max(frame_pixels)) if frame_pixels else None,
                  marked, marked in frame_pixels-obstructed, s.tint)

class TestDomains(TestCase):
    def test_witnesses(self):
        base = Scene(2,3)
        original = build(base)
        self.assertEqual(original, Labels(Q(1,2),True,(-2,2),(-2,2),2,True,'blue'))
        self.assertEqual(build(replace(base,tint='amber')), replace(original,render_token='amber'))
        self.assertEqual(build(replace(base,width=4)), Labels(Q(-1,2),False,(-4,4),(-4,4),4,True,'blue'))
        self.assertEqual(build(replace(base,shift=1)), Labels(Q(1,2),True,(-4,0),(-4,0),0,True,'blue'))
        self.assertEqual(build(replace(base,mask=(2,3))),replace(original,marker_visible=False))
        self.assertFalse(build(replace(base,opening=2)).fits)
        self.assertEqual(build(Scene(4,5,shift=-3,scale=2)).visible,(2,8))
        self.assertIsNone(build(Scene(2,4,shift=12)).visible)
        self.assertEqual(build(Scene(2,4,shift=5)).visible,(-8,-8))

    def test_cartesian_oracle(self):
        n = 0
        for w,a,c,k,m,t in product(range(1,5),range(1,6),(-3,0,3),(1,2,3),
                                  (None,(-2,-2),(0,2),(8,9)),('a','b','c')):
            # The independent raster also explicitly inserts viewport endpoints crossed
            # between projected sample locations; equality matters at odd half-ticks.
            s = Scene(w,a,c,k,m,t)
            ref = independent(s)
            lo,hi = ref.projected_bounds
            # Independent support coverage comes from intervals between neighbouring
            # valid lattice points, so include the clipped boundary witnesses.
            pixel_cells = [(Q((i-2*c)*k,2),Q((i+1-2*c)*k,2)) for i in range(-w,w)]
            support = set()
            for q in (Q(i,2) for i in range(-16,17)):
                for x,y in pixel_cells:
                    if x <= q <= y:
                        support.add(q)
            expected = replace(ref,visible=(min(support),max(support)) if support else None)
            self.assertEqual(build(s),expected,s)
            n += 1
        self.assertEqual(n,2160)

    def test_scope(self):
        base = Scene(2,3)
        for w,o,s,k,m,t in product((2,4),(3,5),(0,1),(2,3),(None,(2,3)),('blue','amber')):
            v = Scene(w,o,s,k,m,t)
            active = set()
            for name,p,q in (('world_geometry',(2,3),(w,o)),('projection',(0,2),(s,k)),
                             ('digital_obstruction',None,m),('appearance','blue',t)):
                if p != q:
                    active.add(name)
            self.assertEqual(audit_change(base,v),frozenset(active))
            if w == 2 and o == 3:
                self.assertEqual(build(v).margin,build(base).margin)
        self.assertEqual(build(replace(base,opening=5)).projected_bounds,build(base).projected_bounds)
        self.assertEqual(build(replace(base,width=3,opening=5)).fits, build(base).fits)
        for s in (Scene(0,1),Scene(3,2,scale=0),Scene(3,2,mask=(3,2)),Scene(3,2,scale=True)):
            with self.assertRaises(ValueError):
                build(s)
