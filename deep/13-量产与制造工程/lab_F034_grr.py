"""Balanced crossed two-way ANOVA for a synthetic gauge study."""
from fractions import Fraction as Q
from itertools import product
import unittest


PART, OPR, REP = ("p1","p2","p3"), ("L","R"), (1,2)


def synthetic(op=2, interaction=1, repeat=1, zero=50):
    part, cell = (-3,0,3), (-1,2,-1)
    return tuple((p,o,r,Q(zero)+part[i]+s*op+s*cell[i]*interaction+t*repeat)
                 for i,p in enumerate(PART) for o,s in zip(OPR,(-1,1))
                 for r,t in zip(REP,(-1,1)))


def mean(a):
    a=tuple(a)
    return sum(a,Q(0))/len(a)


def analyze(samples):
    d={}
    for p,o,r,y in samples:
        if (p,o,r) in d:
            raise ValueError("duplicate observation identity")
        d[p,o,r]=Q(y)
    p=tuple(sorted({key[0] for key in d}))
    o=tuple(sorted({key[1] for key in d}))
    r=tuple(sorted({key[2] for key in d}))
    a,b,c=map(len,(p,o,r))
    if min(a,b,c)<2 or d.keys()!=set(product(p,o,r)):
        raise ValueError("need full crossed balanced grid")
    g=mean(d.values())
    m_p={i:mean(d[i,j,k] for j in o for k in r) for i in p}
    m_o={j:mean(d[i,j,k] for i in p for k in r) for j in o}
    m_po={(i,j):mean(d[i,j,k] for k in r) for i in p for j in o}
    ss=(
        b*c*sum((m_p[i]-g)**2 for i in p),
        a*c*sum((m_o[j]-g)**2 for j in o),
        c*sum((m_po[i,j]-m_p[i]-m_o[j]+g)**2 for i in p for j in o),
        sum((d[i,j,k]-m_po[i,j])**2 for i,j,k in d),
    )
    df=(a-1,b-1,(a-1)*(b-1),a*b*(c-1))
    ms=tuple(s/f for s,f in zip(ss,df))
    mp,mo,mi,me=ms
    v=(me,(mo-mi)/(a*c),(mi-me)/c,(mp-mi)/(b*c))
    total=sum((y-g)**2 for y in d.values())
    return ss,df,ms,v,total


def gauge_share(v):
    if any(x<0 for x in v):
        raise ValueError("negative estimate needs disclosed estimation policy")
    if not sum(v):
        raise ValueError("zero total variation")
    return sum(v[:3])/sum(v)


class Lab(unittest.TestCase):
    def test_full_hand_anova(self):
        s,d,m,v,total=analyze(synthetic())
        self.assertEqual((s,d,m,v,total),((72,48,24,12),(2,1,2,6),(36,48,12,2),
                                          (2,6,5,6),156))
        self.assertEqual((sum(s),sum(d)),(total,11))
        self.assertEqual(gauge_share(v),Q(13,19))

    def test_repeat_and_operator_are_distinct(self):
        a=analyze(synthetic(op=0,interaction=0,repeat=1))
        b=analyze(synthetic(op=2,interaction=0,repeat=0))
        self.assertEqual(a[0][-1],12)
        self.assertEqual(b[0][1],48)
        self.assertEqual(b[0][-1],0)
        self.assertEqual(b[3][1],8)

    def test_interaction_residual_cancels_in_marginals_not_in_cells(self):
        s,d,m,v,total=analyze(synthetic(interaction=1,repeat=0))
        self.assertEqual((s[1],s[2],s[3]),(48,24,0))
        self.assertEqual(v[2],6)
        self.assertEqual(sum(s),total)

    def test_negative_estimate_is_not_silently_clipped(self):
        v=analyze(synthetic(op=Q(1,2)))[3]
        self.assertEqual(v,(2,Q(-3,2),5,6))
        with self.assertRaisesRegex(ValueError,"disclosed"):
            gauge_share(v)

    def test_rows_offsets_and_length_scale(self):
        raw=synthetic()
        expect=analyze(raw)
        self.assertEqual(analyze(tuple(reversed(raw))),expect)
        self.assertEqual(analyze(synthetic(zero=75)),expect)
        scale=1000
        got=analyze(tuple((p,o,r,scale*y) for p,o,r,y in raw))
        self.assertEqual(got[3],tuple(scale*scale*v for v in expect[3]))
        self.assertEqual(gauge_share(got[3]),gauge_share(expect[3]))

    def test_missing_nested_and_duplicate_rejected(self):
        data=synthetic()
        bad=(data[1:],data+(data[0],),
             tuple((p,o,r,y) for p,o,r,y in data
                   if (o=="L" and p=="p1") or (o=="R" and p!="p1")))
        for rows in bad:
            with self.assertRaises(ValueError):
                analyze(rows)


if __name__=="__main__":
    s,d,m,v,total=analyze(synthetic())
    print("synthetic only: SS",s,"df",d,"MS",m,"components EV/OP/INT/PART",v,
          "variance share",gauge_share(v),flush=True)
    unittest.main(verbosity=2)
